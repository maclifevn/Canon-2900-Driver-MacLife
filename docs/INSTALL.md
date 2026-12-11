# Cài driver Canon LBP2900

Gói v0.1.10 dành cho **Mac Apple Silicon chạy macOS 15, 26 hoặc 27** và **Canon LBP2900 thường**, nối USB trực tiếp. Từ v0.1.4, bộ cài nhận macOS 15 (Sequoia) và hai binary yêu cầu tối thiểu macOS 15.0. Bản này giữ phiên USB giữa các lệnh in; bộ kiểm thử tự động với máy in mô phỏng đã chạy trên macOS 15.7.9 và 27.0.1. Từ v0.1.5, driver tự giải phóng lệnh in bị bỏ dở gây lỗi `CAPT: ReserveUnit failed (0x8c)`.

## Cài đặt

1. Tải bộ cài [`Canon-LBP2900-ML-0.1.10.pkg`](https://github.com/abcdch1/Canon-2900-Driver/releases/download/v0.1.10/Canon-LBP2900-ML-0.1.10.pkg).
2. Cắm USB, bật máy in và nạp giấy A4.
3. Chờ các lệnh đang in hoàn tất, rồi mở `Canon-LBP2900-ML-0.1.10.pkg` và làm theo Installer. Có thể cài đè v0.1.0 đến v0.1.9.
4. Trong System Settings → Printers & Scanners, chọn **Canon LBP2900**.
5. In một trang PDF A4, rồi thử PDF hai trang. Giữ lại hàng đợi cũ để có thể quay lại nếu cần.

Bộ cài v0.1.10 **chưa ký Developer ID và chưa được Apple notarize**. Khi mở bằng cách bấm đúp, macOS sẽ chặn với thông báo không kiểm tra được nhà phát triển. Bấm **Xong**, mở System Settings → Privacy & Security, kéo xuống và bấm **Open Anyway** (Vẫn mở) cạnh tên bộ cài, rồi nhập mật khẩu quản trị. Hoặc cài qua Terminal từ thư mục chứa file:

```sh
sudo /usr/sbin/installer -pkg './Canon-LBP2900-ML-0.1.10.pkg' -target /
```

macOS hỏi mật khẩu quản trị khi cài driver. Để đối chiếu checksum, chạy `shasum -a 256 Canon-LBP2900-ML-0.1.10.pkg` từ thư mục chứa file tải về và so với [SHA256SUMS của bản phát hành](https://github.com/abcdch1/Canon-2900-Driver/releases/download/v0.1.10/SHA256SUMS).

Bản thử nghiệm v0.1.10 tự build bằng `make release` nằm trong `dist` với tên `Canon-LBP2900-OpenCAPT-macOS15-27-arm64-0.1.10.pkg`. Chờ hàng đợi in xong rồi cài đè lên bản cũ. Bản tự build chưa ký Developer ID và chưa notarize. Có thể cài qua Terminal từ thư mục chứa file.

```sh
sudo /usr/sbin/installer -pkg './Canon-LBP2900-OpenCAPT-macOS15-27-arm64-0.1.10.pkg' -target /
```

Không cần tắt Gatekeeper/SIP toàn hệ thống hoặc cài bộ Canon LBP3000 trước.

## Ngôn ngữ thông báo

Ở bước **Kiểu cài đặt** của Installer, giữ dấu chọn **Thông báo bằng tiếng Việt** hoặc bỏ dấu chọn để dùng tiếng Anh. Cài bằng Terminal thì mặc định là tiếng Việt. Có thể đổi bất cứ lúc nào bằng cách chạy lại bộ cài, hoặc bằng Terminal:

```sh
# en = tiếng Anh, vi = tiếng Việt
echo en | sudo tee '/Library/Application Support/Canon LBP2900 OpenCAPT/language'
sudo launchctl kickstart -k system/org.opencapt.lbp2900.usb
```

## Kiểm tra lỗi

```sh
lpstat -p Canon_LBP2900_OpenCAPT -v Canon_LBP2900_OpenCAPT
```

URI đúng bắt đầu bằng `canon2900usb://Canon/LBP2900`. Nếu máy chờ kết nối, kiểm tra dây USB và nguồn máy in. Khi hết giấy, nạp giấy rồi nhấn nút trên máy in. Nếu job lỗi làm queue dừng, xử lý lỗi và nhấn Resume trong Print Center; có thể cần gửi lại job.

Log cài đặt: `/var/tmp/canon2900-opencapt-install.log`. Log CUPS nếu có: `/var/log/cups/error_log`. Ghi lại macOS/build, loại chip và việc máy có ra giấy thật hay chỉ báo completed.

Với v0.1.10, thử gửi 10 lệnh in một trang riêng biệt sau khi bật máy in. Nếu lệnh sau dừng, ghi lại số thứ tự lệnh và thông báo trong Print Center. Có thể bật log CUPS, tái hiện lỗi rồi lấy các dòng CAPT cuối cùng.

```sh
sudo cupsctl --debug-logging
# Tái hiện lỗi trước khi lấy log.
sudo tail -n 300 /var/log/cups/error_log | grep 'CAPT:' | tail -n 30
sudo cupsctl --no-debug-logging
```

Dịch vụ `org.opencapt.lbp2900.usb` giữ cổng USB sau khi in. Dùng hàng đợi Canon LBP2900 của gói này cho máy in đã kết nối. Nếu cần quay về driver khác cho cùng máy in, gỡ v0.1.10 để giải phóng phiên USB.

## In từ iPhone, iPad (AirPrint)

Đánh dấu **In từ iPhone, iPad (AirPrint)** ở bước Kiểu cài đặt. Bộ cài bật Printer Sharing, chia sẻ máy in Canon LBP2900 cho mọi người dùng trong mạng và bật dịch vụ `org.opencapt.lbp2900.airprint` quảng bá máy in tên **Canon LBP2900 AirPrint**. Chạy lại bộ cài và bỏ đánh dấu để tắt; máy in thôi được chia sẻ (Printer Sharing của các máy in khác giữ nguyên).

Khi cài bằng Terminal, AirPrint mặc định tắt. Để bật:

```sh
cat > /tmp/canon-airprint.xml <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><array><dict>
<key>choiceIdentifier</key><string>airprint</string>
<key>choiceAttribute</key><string>selected</string>
<key>attributeSetting</key><integer>1</integer>
</dict></array></plist>
EOF
sudo /usr/sbin/installer -pkg './Canon-LBP2900-ML-0.1.10.pkg' -target / -applyChoiceChangesXML /tmp/canon-airprint.xml
```

Kiểm tra quảng bá từ máy Mac:

```sh
dns-sd -B _ipp._tcp,_universal local
```

## Gỡ gói này

Nếu đã tải `uninstall.sh` từ release hoặc đang ở thư mục `dist` của bản tự build:

```sh
sudo /bin/sh ./uninstall.sh
```

Hoặc dùng bản đã cài:

```sh
sudo /bin/sh '/Library/Application Support/Canon LBP2900 OpenCAPT/uninstall.sh'
```

Script kiểm tra receipt và dấu nhận diện của queue, rồi gỡ queue/file của gói này. Không gỡ bộ Canon/PhongBlack hoặc các máy in khác.
