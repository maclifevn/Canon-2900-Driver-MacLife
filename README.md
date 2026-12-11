# Canon 2900 Driver - MacLife

Driver cho máy in **Canon LBP2900** cắm USB trực tiếp vào **Mac Apple Silicon (M1, M2, M3, M4…) chạy macOS 15, 26 hoặc 27**.

Đây là driver cộng đồng, **không do Canon phát hành**, và vẫn đang ở giai đoạn thử nghiệm. Không cần cài bộ Canon LBP3000/PhongBlack. Driver không thay driver Canon cũ, không đổi máy in mặc định và không thay CUPS của Apple.

## Tải về

[**⬇ Tải Canon-LBP2900-ML-0.1.10.pkg**](https://github.com/abcdch1/Canon-2900-Driver/releases/download/v0.1.10/Canon-LBP2900-ML-0.1.10.pkg) (khoảng 120 KB)

| Yêu cầu | |
|---|---|
| Máy Mac | Apple Silicon. Chưa hỗ trợ Mac Intel |
| macOS | 15 Sequoia, 26 hoặc 27 |
| Máy in | Canon LBP2900 thường, nối USB trực tiếp. Chưa hỗ trợ LBP2900+ hoặc in qua mạng |

Các bản cũ và file `SHA256SUMS` để đối chiếu nằm ở trang [Releases](https://github.com/abcdch1/Canon-2900-Driver/releases).

## Cài đặt

1. Cắm USB, bật máy in và nạp giấy A4.
2. Mở file `Canon-LBP2900-ML-0.1.10.pkg` vừa tải.
3. Bộ cài **chưa ký Developer ID**, nên lần đầu macOS sẽ chặn. Bấm **Xong**, vào **System Settings → Privacy & Security**, kéo xuống và bấm **Open Anyway** (Vẫn mở) cạnh tên bộ cài.
4. Ở bước **Kiểu cài đặt** (Installation Type), chọn ngôn ngữ cho thông báo của máy in: giữ dấu chọn **Thông báo bằng tiếng Việt**, hoặc bỏ dấu chọn để dùng tiếng Anh.
5. Làm theo Installer và nhập mật khẩu Mac khi được hỏi.

   Cũng ở bước này, đánh dấu **In từ iPhone, iPad (AirPrint)** nếu muốn in từ điện thoại (xem mục [In từ iPhone, iPad](#in-từ-iphone-ipad)).

Muốn đổi ngôn ngữ hoặc bật, tắt AirPrint sau này, chỉ cần chạy lại bộ cài và chọn lại.

Có thể cài bằng Terminal thay cho bước 2–5 (không bị chặn bởi Gatekeeper; thông báo mặc định bằng tiếng Việt):

```sh
sudo /usr/sbin/installer -pkg ~/Downloads/Canon-LBP2900-ML-0.1.10.pkg -target /
```

Có thể cài đè lên mọi bản cũ (v0.1.0 trở đi) sau khi các lệnh đang in đã xong.

## In

Trong hộp thoại in, chọn máy in **Canon LBP2900**. Mặc định là khổ A4, đen trắng, 600 dpi.

**Khổ giấy:** máy in không tự nhận ra khổ giấy trong khay; nó in theo khổ bạn chọn khi in. Bỏ vào khay đúng khổ giấy đã chọn (A4, A5, Letter…) và chỉnh thanh gạt cho vừa. Muốn thu nhỏ tài liệu trên giấy A4 thì giữ khổ A4 và giảm Tỷ lệ (Scale) hoặc in nhiều trang trên một tờ; đừng chọn A5 khi trong khay là giấy A4, vì trang A5 sẽ chỉ chiếm một phần tờ giấy. Nếu muốn dùng làm máy in mặc định, vào System Settings → Printers & Scanners → **Default printer** và chọn Canon LBP2900.

## In từ iPhone, iPad

Từ v0.1.8, iPhone và iPad in được qua AirPrint, thông qua máy Mac đang cắm máy in. Đánh dấu **In từ iPhone, iPad (AirPrint)** ở bước Kiểu cài đặt. Trên iPhone: Chia sẻ → **In** → chọn **Canon LBP2900 AirPrint**.

- Máy Mac phải đang bật và không ngủ; iPhone và Mac dùng cùng mạng Wi-Fi.
- Lựa chọn này bật **Printer Sharing** của macOS và cho mọi thiết bị trong mạng in vào máy in Canon LBP2900. Ở mạng công cộng nên tắt.
- macOS không tự quảng bá máy in dùng driver riêng cho iPhone. Driver chạy một dịch vụ nhỏ quảng bá máy in kiểu AirPrint (giống cách của Printopia); lệnh in từ iPhone vẫn đi qua hàng đợi in của Mac như bình thường.
- macOS lưu lựa chọn **Everyone** (Mọi người) trong Sharing thành "mọi tài khoản trên Mac", nên từ chối lệnh in từ iPhone, và macOS tự đặt lại danh sách này. Từ v0.1.10, dịch vụ AirPrint tự mở lại cho mọi người dùng trong vòng một phút. Nếu bạn chỉ cho phép một số người dùng cụ thể, dịch vụ giữ nguyên lựa chọn đó, và iPhone sẽ không in được.

## Xử lý lỗi thường gặp

Thông báo lỗi hiện trong cửa sổ hàng đợi in (Print Center) kèm cách xử lý, bằng ngôn ngữ bạn chọn lúc cài. Các lỗi driver nhận biết được: hết giấy, kẹt giấy, mở nắp, không có hộp mực, máy cần sửa chữa, kết nối USB không hợp lệ, mất kết nối và máy in không phản hồi.

**macOS tự tạo thêm máy in "Canon LBP2900" khi bật máy in hoặc khi thêm bằng nút +.** Mỗi lần máy in được bật hoặc cắm USB, macOS tự tạo một máy in đi qua đường USB chung của Apple, đường mà driver không chạy ổn định. Từ v0.1.7, driver xử lý việc này trong vài giây: nếu đã có máy in Canon LBP2900 dùng đúng đường USB riêng thì xóa bản trùng; nếu chưa có thì chuyển máy in mới sang đường USB riêng và tự in tiếp lệnh đang chờ.

**Lỗi `CAPT: ReserveUnit failed`.** Máy in vẫn đang giữ một lệnh in cũ bị bỏ dở. Từ v0.1.5, driver tự giải phóng lệnh cũ. Nếu lỗi vẫn hiện, xóa lệnh in đang dừng, tắt máy in khoảng 10 giây, bật lại rồi in lại.

**Hết giấy hoặc kẹt giấy.** Nạp giấy hoặc gỡ giấy kẹt, nhấn nút trên máy in, rồi bấm Resume trong cửa sổ hàng đợi in. Có thể cần gửi lại lệnh in.

Xem thêm cách lấy log để báo lỗi trong [hướng dẫn cài và gỡ](docs/INSTALL.md). Hỏi đáp tại [cộng đồng MacLife và Đồng bọn](https://www.facebook.com/groups/maclife.vn).

## Gỡ cài đặt

```sh
sudo /bin/sh '/Library/Application Support/Canon LBP2900 OpenCAPT/uninstall.sh'
```

Lệnh này chỉ gỡ máy in và file của driver này, không đụng tới driver Canon khác hoặc máy in khác.

## Tình trạng thử nghiệm

- Đã in thử trên LBP2900 thật: v0.1.0 (03/10/2026), v0.1.5 và v0.1.7 trên macOS 15.7 (07/12/2026). Với v0.1.7 đã thử in nhiều trang, chọn thông báo tiếng Việt, tự xóa máy in trùng và tự hoàn tất lệnh in khi máy in trả lời chậm. In từ iPhone qua AirPrint đã thử thành công (08/12/2026) bằng cách quảng bá thủ công giống dịch vụ của v0.1.8.
- Các bản đều qua kiểm thử tự động với máy in mô phỏng, gồm in nhiều lệnh liên tiếp và phục hồi khi máy in bị giữ bởi lệnh cũ.
- Chưa thử: Mac Intel, LBP2900+, in qua mạng, nhiều LBP2900 cùng lúc. Việc tiếp tục lệnh in sau khi hết giấy còn cần thử thêm trên máy thật.

Nếu bạn dùng thử, hãy báo kết quả (máy Mac, phiên bản macOS, in được hay không) ở trang [Issues](https://github.com/abcdch1/Canon-2900-Driver/issues) hoặc trong nhóm MacLife.

## Lịch sử phiên bản

| Bản | Thay đổi chính |
|---|---|
| 0.1.10 | AirPrint không còn bị từ chối sau khi macOS tự đặt lại danh sách người dùng của máy in chia sẻ |
| 0.1.9 | Báo đúng khổ giấy đã chọn (A5, Letter, Legal…) cho máy in; trước đây luôn báo A4 |
| 0.1.8 | In từ iPhone, iPad qua AirPrint (lựa chọn khi cài) |
| 0.1.7 | Chọn thông báo tiếng Việt hoặc tiếng Anh lúc cài; thông báo dễ hiểu kèm cách xử lý; báo thêm lỗi không có hộp mực, máy cần sửa chữa, kết nối không hợp lệ; tự sửa hoặc xóa máy in macOS tự tạo khi bật máy in; không còn báo lỗi sau khi đã in xong; đếm trang theo tờ thực sự ra khỏi máy và báo khi thiếu trang |
| 0.1.6 | Bộ cài nhỏ lại từ 8,5 MB còn khoảng 120 KB; mã nguồn đăng riêng cạnh bộ cài |
| 0.1.5 | Tự giải phóng lệnh in bị bỏ dở (lỗi ReserveUnit); tự sửa máy in thừa đi qua USB chung |
| 0.1.4 | Hỗ trợ macOS 15 Sequoia |
| 0.1.3 | Giữ phiên USB giữa các lệnh in để lệnh sau không bị kẹt |
| 0.1.0–0.1.2 | Bản đầu tiên; đổi tên máy in thành Canon LBP2900; thêm liên kết cộng đồng |

Chi tiết từng bản nằm trong [docs/releases](docs/releases).

## Dành cho nhà phát triển

### Build từ mã nguồn

Cần Mac Apple Silicon và Xcode Command Line Tools. Không cần mạng: mã nguồn captdriver và CUPS đã nằm trong `third_party/source`.

```sh
make release
```

Bộ cài và mã nguồn tương ứng được tạo trong `dist/`. Bản tự build chỉ ký ad-hoc và chưa notarize; xem [quy trình notarize](docs/NOTARIZE.md) nếu có tài khoản Apple Developer.

| Lệnh | Việc làm |
|---|---|
| `make build` | Biên dịch filter, backend USB và PPD (deployment target macOS 15.0, arm64) |
| `make test` | Kiểm thử tự động với máy in mô phỏng; không cài gì và không gửi lệnh in thật |
| `make package` | Build và đóng gói `.pkg` |
| `make verify` | Kiểm tra gói: chữ ký, deployment target, PPD, payload và checksum |

### Thành phần được cài

| Thành phần | Đường dẫn |
|---|---|
| Filter CAPT | `/usr/libexec/cups/filter/canon2900-rastertocapt` |
| Backend USB riêng | `/usr/libexec/cups/backend/canon2900usb` |
| Dịch vụ giữ phiên USB | `/Library/LaunchDaemons/org.opencapt.lbp2900.usb.plist` |
| Dịch vụ tự sửa hoặc xóa máy in macOS tự tạo |
| Dịch vụ quảng bá AirPrint (chỉ chạy khi bật lựa chọn AirPrint) | `/Library/LaunchDaemons/org.opencapt.lbp2900.airprint.plist` | `/Library/LaunchDaemons/org.opencapt.lbp2900.queuefix.plist` |
| PPD | `/Library/Printers/PPDs/Contents/Resources/Canon-LBP2900-OpenCAPT.ppd` |
| Hướng dẫn, giấy phép, công cụ gỡ | `/Library/Application Support/Canon LBP2900 OpenCAPT/` |
| Log cài đặt | `/var/tmp/canon2900-opencapt-install.log` |

Hàng đợi in tên `Canon_LBP2900_OpenCAPT`, hiển thị là **Canon LBP2900**, dùng URI `canon2900usb://`. Không có kernel extension, không cần tắt SIP hay Gatekeeper.

### Thay đổi so với upstream

Driver dựa trên [ValdikSS/captdriver](https://github.com/ValdikSS/captdriver) và backend USB Darwin của [OpenPrinting CUPS](https://github.com/OpenPrinting/cups). Các thay đổi chính:

- Backend riêng chỉ nhận LBP2900, dùng USB class của Apple và giữ phiên USB qua các lệnh in liên tiếp; ghép các đoạn phản hồi CAPT bị chia nhỏ và bỏ dữ liệu cũ ở đầu lệnh mới.
- Ghi nhớ lệnh CAPT đang giữ máy in; lệnh sau tự gửi ReleaseUnit cho lệnh bị bỏ dở và thử ReserveUnit lại tối đa ba lần.
- Dịch vụ `org.opencapt.lbp2900.queuefix` theo dõi cấu hình CUPS và xử lý mọi hàng đợi dùng PPD này nhưng đi qua `usb://` của Apple (do `makequeuesagent` của macOS tạo mỗi khi máy in kết nối, hoặc thêm bằng nút +): xóa nếu đã có hàng đợi `canon2900usb` cho cùng máy in và hàng đợi mới không có lệnh in, ngược lại chuyển sang `canon2900usb` rồi bật lại hàng đợi; filter từ chối chạy qua `usb://`.
- Luôn cập nhật trạng thái mở rộng; báo `PAGE:` theo bộ đếm Printed của máy in (khi tờ giấy in xong), hiện tiến độ "Đã in N/M trang" và báo lỗi nếu máy in xác nhận xong lệnh mà thiếu tờ; báo hết giấy, kẹt giấy, mở nắp qua CUPS.
- Giới hạn số lần chờ máy in; hết thời gian thì báo lỗi thay vì báo in thành công.
- Từ chối input rỗng hoặc sai định dạng; chỉ nhận raster đơn sắc 600 dpi.
- Thông báo cho người dùng bằng tiếng Việt hoặc tiếng Anh (chọn lúc cài, lưu ở `/Library/Application Support/Canon LBP2900 OpenCAPT/language`); chi tiết kỹ thuật nằm ở các dòng DEBUG của log CUPS. Báo thêm trạng thái không có hộp mực, service call và kết nối không hợp lệ.
- Dịch vụ `org.opencapt.lbp2900.airprint` (chạy khi có file `airprint-enabled`) đăng ký máy in đang chia sẻ với Bonjour dưới dạng `_ipp._tcp,_universal` kèm khóa `URF`, trỏ về CUPS của Mac; macOS không tự làm việc này cho máy in không dùng driver AirPrint.
- Báo khổ giấy cho máy in theo kích thước trang (upstream lấy nhầm MediaType nên luôn báo A4).
- Tránh tràn bộ đệm khi một band nén lớn hơn giới hạn của máy in.

Toàn bộ khác biệt với upstream nằm trong [patches/](patches). Xem thêm [SOURCE.md](SOURCE.md), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) và [docs/HARDWARE-TEST.md](docs/HARDWARE-TEST.md).

### Giấy phép

GPL-3.0 cho driver và mã đóng gói ([LICENSE](LICENSE)). Backend USB giữ giấy phép Apache-2.0 của CUPS. Mã nguồn tương ứng của mỗi bản được đăng cạnh bộ cài trong trang Releases.
