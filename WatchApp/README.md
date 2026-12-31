# Hướng dẫn Build, Ký & Cài `VietWatchNav.bin` Mini-Map lên Huawei Watch GT 4 / GT 2 46mm

Tất cả đều **100% miễn phí, không cần Mac, không cần cài Java/DevEco Studio** — chỉ dùng PowerShell (có sẵn OpenSSL từ Git for Windows) và **GitHub Actions**.

> **Lưu ý bảo mật (quan trọng):** Repo GitHub đang để **Public**, **TUYỆT ĐỐI KHÔNG** commit file `.p12`, `.cer`, `.p7b`, `password.txt` hay UDID vào Git. Đã thêm hết vào `.gitignore`, và khi ký trên GitHub Actions thì lưu vào **GitHub Secrets** (được mã hóa riêng).

---

## Bước 1: Tạo khóa EC P-256 & CSR ngay trên Windows (2 giây)
Mở PowerShell tại thư mục dự án và chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\generate-watch-key.ps1
```

Script sẽ tạo trong thư mục `signing/` (đã gitignore):
- `signing/mykey.p12` (khóa ký của bạn)
- `signing/mykey.csr` (upload lên Huawei)
- `signing/password.txt` (mật khẩu keystore)

---

## Bước 2: Lấy 2 file `.cer` và `.p7b` trên AppGallery Connect (miễn phí)
Vào `https://developer.huawei.com` → **AppGallery Connect**:
1. **Certificates, App ID and Profiles → Certificates → New**:
   - Loại: **Debug**
   - Upload file `signing/mykey.csr`
   - Tải về file `.cer` → lưu thành `signing/mykey-debug.cer`.
2. **Devices → Add**:
   - Loại: **Sports watch** *(lite wearable)*
   - Dán mã **UDID đồng hồ của bạn**.
3. **My projects → Create project → Add app**:
   - Nền tảng: **HarmonyOS**
   - Thiết bị: **Sports watch**
   - Package name (bắt buộc đúng chính xác): **`com.vietwatchnav.watch`**
   - Không cần tích quyền đặc biệt nào.
4. **Profiles → Add**:
   - Chọn app `com.vietwatchnav.watch`
   - Loại: **Debug**
   - Chọn certificate vừa tạo + chọn đồng hồ vừa thêm
   - Tải file `.p7b` → lưu thành `signing/profiles/com.vietwatchnav.watch.p7b`.

*(Mỗi người bạn muốn cài chung chỉ cần thêm UDID đồng hồ của họ vào bước 2 rồi tải lại file `.p7b`.)*

---

## Bước 3: Lưu 4 GitHub Secrets để GitHub Actions tự ký `VietWatchNav.bin`
Chạy 3 lệnh sau trong PowerShell để copy chuỗi Base64 của 3 file (không lo lộ ra ngoài):

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("signing\mykey.p12")) | Set-Clipboard
# Vào GitHub Repo -> Settings -> Secrets and variables -> Actions -> New repository secret
# Tạo: HW_KEYSTORE_B64  (dán clipboard)

[Convert]::ToBase64String([IO.File]::ReadAllBytes("signing\mykey-debug.cer")) | Set-Clipboard
# Tạo: HW_CERT_B64  (dán clipboard)

[Convert]::ToBase64String([IO.File]::ReadAllBytes("signing\profiles\com.vietwatchnav.watch.p7b")) | Set-Clipboard
# Tạo: HW_PROFILE_B64  (dán clipboard)

Get-Content "signing\password.txt" -Raw | Set-Clipboard
# Tạo: HW_SIGN_PASSWORD  (dán clipboard)
```

Sau đó vào tab **Actions** trên GitHub:
1. Chạy **`Build Watch App (.bin)`** → chọn `watch_model` (`gt4` hoặc `gt2-46mm`), `compatible_api` (`6` cho GT 4, `3` cho GT 2) → tải **`VietWatchNav.bin`**.
2. Chạy **`Build GT 4 BLE Mini-Map IPA (VietWatchNav + HuaSideload)`** → tải **`VietWatchNav-GT4-BLE-unsigned.ipa`**.

---

## Bước 4: Cài lên iPhone & nạp lên đồng hồ
1. Cài **`VietWatchNav-GT4-BLE-unsigned.ipa`** lên iPhone bằng **Sideloadly / SideStore**.
2. Mở app trên iPhone → kết nối Bluetooth (pair) với đồng hồ *(để tắt "Send setup after pairing" nếu đồng hồ đang dùng chung với Huawei Health!)*.
3. Copy file **`VietWatchNav.bin`** vào iPhone → vào tab **Install → Watch apps → Install from Files (.bin)…** → chọn `VietWatchNav.bin`.
4. Kiểm tra **Bundle ID app** hiển thị trong mục **VietWatchNav** trên iPhone: nếu Sideloadly/SideStore có thêm hậu tố Team ID (ví dụ `com.vietwatchnav.app.XXXXXX`), hãy chạy lại workflow `Build Watch App (.bin)` và nhập đúng Bundle ID đó vào ô `phone_bundle_id` để 2 chiều đồng hồ ↔ iPhone nhận nhau.
5. Mở app **VietWatchNav** trên đồng hồ → bấm **Gửi Mini-Map mẫu lên đồng hồ** trên iPhone → xem Mini-Map hiện trực tiếp trên mặt đồng hồ tròn! Sau đó bấm **Mở Bản Đồ & Dẫn Đường** để đi đường thật.


---

## Ghi chú cho GT 2 46mm (thử nghiệm)
Chưa kiểm tra trên máy thật; firmware GT 2 có thể không cho cài app ngoài.

- Khi ghép nối, để **Pairing method: Automatic**. Nếu không ghép được, thử **HiChain Lite**.
- Lỗi **103 ngay sau 10%**: sai UDID, chứng chỉ hoặc tên gói trong `.p7b`.
- GT 2 firmware 11.2.17.6 báo **API 3** (dòng `App platform` trong tab **Log**), nên build với `compatible_api` là `3`.
- GT 2 không gửi UDID. Tính bằng `tools/watch-device-id.py` (chưa xác nhận trên GT 2) hoặc xem trong DevEco Assistant trên Android.
- Ký trên máy Mac: `tools/watch-signing.sh init`, rồi `tools/watch-signing.sh sign <thư mục artifact>`.
- Nếu Sideloadly đổi Bundle ID, sửa file chưa ký bằng `tools/set-phone-package.py` thay vì build lại.
- Lỗi **103 sau 50%**: đồng hồ từ chối nội dung gói; gửi log để kiểm tra.
- Vẫn không cài được: dùng chỉ đường qua thông báo Huawei Health, không cần app trên đồng hồ.
- Nếu AppGallery Connect báo **package name already exists**, đăng ký tên khác và nhập tên đó vào ô `watch_package` của **cả hai** workflow. Khi ký trên máy Mac, đặt `WATCH_PACKAGE=<tên đó>`.
