# Công cụ lịch sử

Các tệp dưới phase0/work giữ nguyên đường dẫn tương đối từ work, bao gồm launcher, worker và cấu hình. Công cụ xuất slide nằm trong presentation/work ở máy nghiên cứu. Không chạy script trực tiếp từ thư mục lưu trữ vì các đường dẫn gốc sẽ sai.

Để tái lập một tác vụ cũ, dùng bản sao repo riêng có đủ môi trường và đầu vào. Từ gốc bản sao, kiểm tra không có tệp cùng tên trước khi phục hồi cấu trúc cũ.

~~~powershell
$source = (Resolve-Path .\_archive\phase0).Path
$files = Get-ChildItem -LiteralPath $source -File -Recurse
foreach ($file in $files) {
    $relative = $file.FullName.Substring($source.Length + 1)
    if (Test-Path -LiteralPath $relative) { throw "Existing file: $relative" }
}
Copy-Item -Path .\_archive\phase0\work\* -Destination .\work -Recurse
~~~

Các tệp này không cần thiết cho hai launcher trong work/cli. Không chép dữ liệu hay checkpoint vào thư mục lưu trữ mã.
