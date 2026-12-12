"""Squared Euclidean ground cost, mean squared displacement = epsilon.

The paired empirical coupling upper-bounds W2 squared. A W2 radius is sqrt(epsilon).
Only internal training rows shift. Validation and labels remain unchanged.
This implements the appendix constraint, with no clipping.
"""
import copy
import hashlib
import json
import math
from abc import ABC, abstractmethod
from pathlib import Path

import numpy as np
import torch
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import beta
import stage1p5 as d


def wilks_n(R, alpha):
    if not (0 < R < 1 and 0 < alpha < 1):
        raise ValueError("R and alpha must lie in (0,1)")
    return math.ceil(math.log1p(-alpha) / math.log(R))


def beta_lower(s, k, alpha=.95):
    return beta.ppf(1-alpha, s+.5, k-s+.5)


class GaussianShift:
    def __call__(self, x, y, epsilon, rng):
        if epsilon < 0 or not np.isfinite(epsilon):
            raise ValueError("epsilon must be finite and nonnegative")
        noise = rng.normal(size=x.shape)
        noise *= np.sqrt(epsilon / np.mean(np.sum(noise**2, axis=1)))
        shifted = np.asarray(x, dtype=np.float64) + noise
        cost = np.mean(np.sum((shifted-x)**2, axis=1))
        if not np.isclose(cost, epsilon, atol=1e-8, rtol=0):
            raise AssertionError((cost,epsilon))
        return shifted, y.copy()


class LR:
    """Mean logistic loss + gamma/2 times squared norm, including intercept."""
    def __init__(self, dimensions, gamma):
        self.theta = np.zeros(dimensions+1)
        self.gamma = gamma

    def fit(self, x, y):
        design = np.column_stack([x,np.ones(len(x))])
        def objective(theta):
            logits = design@theta
            loss = np.mean(np.logaddexp(0,logits)-y*logits)+self.gamma*np.dot(theta,theta)/2
            grad = design.T@(expit(logits)-y)/len(y)+self.gamma*theta
            return loss,grad
        def hessian(theta):
            p = expit(design@theta)
            return design.T@((p*(1-p))[:,None]*design)/len(y)+self.gamma*np.eye(design.shape[1])
        # Stage 2 numerical fallback: SciPy trust-exact can fail internally
        # on finite, strongly convex inputs. Preserve the objective and tolerance.
        self.solver_fallback = False
        try:
            result = minimize(objective,self.theta,jac=True,hess=hessian,method="trust-exact",
                              options={"gtol":1e-10,"maxiter":1000})
            theta = result.x
        except (ValueError, np.linalg.LinAlgError):
            theta = self.theta.copy()
            self.solver_fallback = True
        if not np.all(np.isfinite(theta)):
            theta = self.theta.copy()
        if np.linalg.norm(objective(theta)[1]) > 1e-9:
            self.solver_fallback = True
            for _ in range(100):
                value, gradient = objective(theta)
                if np.linalg.norm(gradient) <= 1e-9:
                    break
                direction = np.linalg.solve(hessian(theta), gradient)
                step = 1.
                while step > 2**-40:
                    candidate = theta-step*direction
                    if objective(candidate)[0] <= value-1e-4*step*np.dot(gradient,direction)+1e-15:
                        break
                    step *= .5
                theta = candidate
        residual = np.linalg.norm(objective(theta)[1])
        if not np.isfinite(residual) or residual > 1e-7:
            raise RuntimeError(f"LR minimizer gradient residual {residual}")
        self.theta = theta
        self.residual = float(residual)
        return self

    def predict_proba(self,x):
        x = np.atleast_2d(x)
        return expit(x@self.theta[:-1]+self.theta[-1])

    def predict_crisp(self,x):
        return (self.predict_proba(x)>.5).astype(int)


def train(family,x,y,vx,vy,seed,gamma,depth=3,width=128):
    if family=="LR":
        model = LR(x.shape[1],gamma)
        # Reference and fresh fits use genuinely different initial parameters.
        # Strong convexity still leads to the same optimum on identical data.
        model.theta = np.random.default_rng(seed).normal(size=x.shape[1]+1)
        model.fit(x,y)
    else:
        model = d.CorrectedMLP(x.shape[1],depth,"relu",width,seed,.4)
        model.fit(x,y,vx,vy,epochs=100,lr=.001,batch_size=128,verbose=False)
        model.eval()
    model.identity=(seed,family,depth,width,hashlib.sha256(x.tobytes()).hexdigest())
    return model


def sample_one(sampler,stream):
    return sampler.sample(1,np.random.default_rng(stream),"cert")[0]


def fine_tune(original,x,y,steps,eta,gamma,seed):
    model = copy.deepcopy(original)
    if isinstance(model,LR):
        design = np.column_stack([x,np.ones(len(x))])
        for _ in range(steps):
            grad = design.T@(model.predict_proba(x)-y)/len(y)+gamma*model.theta
            model.theta -= eta*grad
        return model
    torch.manual_seed(seed)
    model.train()
    tx = torch.as_tensor(x,dtype=torch.float32)
    ty = torch.as_tensor(y,dtype=torch.float32)
    optimizer = torch.optim.SGD(model.parameters(),lr=eta,weight_decay=gamma)
    for _ in range(steps):
        optimizer.zero_grad()
        loss = torch.nn.functional.binary_cross_entropy(model(tx),ty)
        loss.backward()
        optimizer.step()
    return model.eval()


class ModelSpaceSampler(ABC):
    @abstractmethod
    def sample(self,k,rng,role):
        """Return models with immutable checkpoint IDs and identifying tuples."""


class StoredDSampler(ModelSpaceSampler):
    """Read-only adapter preserves D's saved role partitions and checkpoint IDs.

    Original M remains outside this interface. D's auxiliary E2 maps to guide,
    E1 maps to cert, and the saved evaluation partition maps to eval.
    """
    scenario = None

    def __init__(self,folder):
        self.folder = Path(folder)
        self.manifest = json.loads((self.folder/"manifest.json").read_text())
        if self.manifest["scenario"]!=self.scenario:
            raise ValueError("Wrong scenario")
        self.ledger = json.loads((self.folder/"pool.json").read_text())["models"]
        self.roles = json.loads((self.folder/"draws.json").read_text())
        data = d.Dataset(self.manifest["dataset"])
        self.dimensions = len(data.continuous_columns)
        self.used = set()

    def sample(self,k,rng,role):
        ids = self.roles[{"guide":"check","cert":"cert","eval":"evaluation"}[role]]
        if k!=len(ids) or self.used.intersection(ids):
            raise ValueError("Role size differs or checkpoint reuse")
        self.used.update(ids)
        result=[]
        for i in ids:
            info=self.ledger[i]
            model=d.MLPClassifier(self.dimensions,info["layers"],"relu",info["width"],info["seed"],.4)
            model.load_state_dict(torch.load(self.folder/f"model_{i}.pt",weights_only=True))
            model.eval()
            model.checkpoint_id=str(self.folder/f"model_{i}.pt")
            model.identity=(info["seed"],info["layers"],info["width"],info["indices_hash"])
            result.append(model)
        return result


class BootstrapSampler(StoredDSampler):
    scenario="Bootstrap"


class SeedSampler(StoredDSampler):
    scenario="Seed"


class ArchSampler(StoredDSampler):
    scenario="Architecture"


class WassersteinFTSampler(ModelSpaceSampler):
    def __init__(self,original,x,y,epsilon,steps,eta,gamma):
        self.original,self.x,self.y=original,x,y
        self.epsilon,self.steps,self.eta,self.gamma=epsilon,steps,eta,gamma
        self.used=set()

    def sample(self,k,rng,role):
        if role not in ("guide","cert","eval"):
            raise ValueError(role)
        models=[]
        for _ in range(k):
            stream=int(rng.integers(0,2**31-1))
            if stream in self.used:
                raise ValueError("RNG stream reuse")
            self.used.add(stream)
            x,y=GaussianShift()(self.x,self.y,self.epsilon,np.random.default_rng(stream))
            model=fine_tune(self.original,x,y,self.steps,self.eta,self.gamma,stream)
            model.checkpoint_id=f"{role}/shift-{stream}/ft-{self.steps}"
            model.identity=(stream,self.epsilon,self.steps,hashlib.sha256(x.tobytes()).hexdigest())
            models.append(model)
        return models


class WassersteinFullRetrainSampler(WassersteinFTSampler):
    def __init__(self,family,x,y,vx,vy,epsilon,gamma):
        super().__init__(None,x,y,epsilon,0,0,gamma)
        self.family,self.vx,self.vy=family,vx,vy

    def sample(self,k,rng,role):
        if role not in ("guide","cert","eval"):
            raise ValueError(role)
        models=[]
        for _ in range(k):
            stream=int(rng.integers(0,2**31-1))
            if stream in self.used:
                raise ValueError("RNG stream reuse")
            self.used.add(stream)
            x,y=GaussianShift()(self.x,self.y,self.epsilon,np.random.default_rng(stream))
            model=train(self.family,x,y,self.vx,self.vy,stream,self.gamma)
            model.checkpoint_id=f"{role}/shift-{stream}/full"
            model.identity=(stream,self.epsilon,"full",hashlib.sha256(x.tobytes()).hexdigest())
            models.append(model)
        return models
