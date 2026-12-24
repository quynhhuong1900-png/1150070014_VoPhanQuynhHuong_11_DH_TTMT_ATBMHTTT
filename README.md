# Kiểm tra quyền truy cập dư thừa trong hệ điều hành Linux và Windows

Xây dựng quy trình thu thập, chuẩn hóa lược đồ Cross-OS và mô hình CrossOS-GBDT phát hiện quyền truy cập dư thừa trên hệ điều hành Linux và Windows

## 1. Thông tin sinh viên

- Họ và tên: Võ Phan Quỳnh Hương
- Mã số sinh viên: 1150070014
- Lớp: 11_TTMT
- Khóa: 11
- Năm học: 2026 - 2027
- Môn học: An toàn bảo mật hệ thống thông tin
- Giảng viên hướng dẫn: ThS. Phạm Trọng Huynh
- Khoa: Công nghệ thông tin
- Trường: Đại học Tài nguyên và Môi trường TP. Hồ Chí Minh
- GitHub Repository: https://github.com/quynhhuong1900-png/1150070014_VoPhanQuynhHuong_11_DH_TTMT_ATBMHTTT

## 2. Giới thiệu đề tài

Quyền truy cập dư thừa (như `chmod 777`, gắn bit SUID/SGID không cần thiết trên Linux hoặc cấp `Everyone: Full Control` trên Windows) và hiện tượng tích lũy quyền (permission creep) tạo ra bề mặt tấn công lớn cho hệ thống. Do Linux (UID/GID, bit `rwx`, SUID/SGID, Capabilities) và Windows (SID, NTFS ACL, kế thừa) dùng hai mô hình phân quyền khác nhau, đề tài hướng tới xây dựng một quy trình kiểm tra chung cho cả hai hệ điều hành.

Mục tiêu nghiên cứu:

- MT1: Chuẩn hóa dữ liệu phân quyền Linux và Windows về một lược đồ đặc trưng chung 9 cột (Cross-OS Schema).
- MT2: Xây dựng mô hình CrossOS-GBDT (Gradient Boosting nhạy chi phí) phát hiện quyền dư thừa trên dữ liệu mất cân bằng.
- MT3: Đối chuẩn mô hình đề xuất với 4 phương pháp từ các nghiên cứu đã công bố (Creeper, Fuzzy Logic, Static POLP, ARM Rules) bằng kiểm định thống kê.

Quy trình thực nghiệm gồm 5 bước:

1. Quét dữ liệu phân quyền trên máy thật Linux (Ubuntu WSL) và Windows 11 (NTFS).
2. Làm sạch dữ liệu và chuẩn hóa về lược đồ Cross-OS.
3. Huấn luyện mô hình CrossOS-GBDT.
4. Đối chuẩn 5 mô hình trên cùng tập Test (`n = 181`).
5. Kiểm định thống kê (5-Fold CV, Paired t-test, McNemar exact test) và kiểm tra quá khớp.

## 3. Cấu trúc thư mục

*(Điều chỉnh lại tên thư mục và tên tệp bên dưới cho khớp với repository thực tế của bạn trước khi nộp)*

```text
ten-repository/
├── src/
│   ├── scan_linux.py                 # Script thu thập và gán nhãn quyền trên Linux (Ubuntu WSL)
│   ├── scan_windows.ps1              # Script PowerShell thu thập quyền trên Windows (NTFS)
│   └── chay_mo_hinh.py               # Script làm sạch, huấn luyện CrossOS-GBDT và đối chuẩn
├── data/
│   ├── linux_permissions.csv         # Dữ liệu thô thu thập từ Linux (309 bản ghi)
│   ├── windows_permissions.csv       # Dữ liệu thô thu thập từ Windows (1.005 bản ghi)
│   └── dataset_clean.csv             # Dữ liệu sau làm sạch theo Cross-OS Schema (905 x 9)
├── figures/                          # 7 hình ảnh, biểu đồ và ảnh minh chứng trong báo cáo
│   ├── hinh1_phan_bo_nhan.png
│   ├── hinh2_ma_tran_tuong_quan.png
│   ├── hinh3_log_loss_f1.png
│   ├── hinh4_minh_chung_chay_code.png
│   ├── hinh5_ma_tran_nham_lan.png
│   ├── hinh6_doi_chuan_tap_test.png
│   └── hinh7_5fold_cv.png
├── tables/                           # Tệp bảng biểu đối chiếu (Bảng 1 - Bảng 16), nếu xuất riêng
├── docs/                             # Tài liệu minh họa liên quan (nếu có)
└── README.md
```

## 4. Yêu cầu môi trường và cài đặt

- Hệ điều hành: Windows 11 (hỗ trợ PowerShell) và Ubuntu Linux trên WSL.
- Ngôn ngữ: Python 3.
- Thư viện: Toàn bộ mã Python chỉ sử dụng thư viện chuẩn (`os`, `stat`, `csv`, `math`, `random`, `collections`), không cần cài đặt thêm thư viện bên ngoài qua `pip`.

Tải repository về máy:

```bash
git clone [git clone https://github.com/quynhhuong1900-png/1150070014_VoPhanQuynhHuong_11_DH_TTMT_ATBMHTTT.git]
cd [1150070014_VoPhanQuynhHuong_11_DH_TTMT_ATBMHTTT]
```

## 5. Hướng dẫn chạy chương trình

Lưu ý về đường dẫn: trong mã nguồn gốc, các tệp dữ liệu được lưu và đọc trực tiếp tại thư mục làm việc `C:\BaiCuoiKy` (tương ứng `/mnt/c/BaiCuoiKy` trên WSL). Hãy đặt các script và tệp CSV cùng thư mục khi chạy, hoặc cập nhật đường dẫn trong mã nguồn nếu chạy từ cấu trúc thư mục `src/` và `data/`.

1. Thu thập dữ liệu trên Linux (chạy trên Windows PowerShell hoặc terminal Ubuntu WSL):

   - Script tạo 30 tệp mẫu trong `~/lab_linux` với các mode `644`, `755`, `600`, `777`, `666`, `4755`, `2775` và quét `/usr/bin` (140 bản ghi, mức High), `/etc` (120 bản ghi, mức High), `/var/log` (19 bản ghi, mức Medium), `~/lab_linux` (30 bản ghi, mức Medium).
   - Kết quả xuất ra tệp `linux_permissions.csv` (309 bản ghi, gồm 17 bản ghi dư thừa).

   ```bash
   wsl python3 scan_linux.py
   ```

2. Thu thập dữ liệu trên Windows (chạy trên Windows PowerShell):

   - Sử dụng `Get-Acl` / `icacls` để quét `C:\Program Files`, `C:\Users\Public` và thư mục thực hành `C:\BaiCuoiKy\lab_windows` (30 tệp `report_1.txt` đến `report_30.txt`) cho các nhóm `Administrators`, `SYSTEM`, `Users`, `Everyone`.
   - Kết quả xuất ra tệp `windows_permissions.csv` (1.005 bản ghi, gồm 45 bản ghi dư thừa).

   ```powershell
   .\scan_windows.ps1
   ```

3. Làm sạch dữ liệu, huấn luyện CrossOS-GBDT và đối chuẩn 5 mô hình:

   - Chạy tại thư mục chứa đồng thời `linux_permissions.csv` và `windows_permissions.csv`:

   ```powershell
   wsl python3 chay_mo_hinh.py
   ```

   *(Hoặc chạy `python3 chay_mo_hinh.py` nếu mở trực tiếp trong môi trường Ubuntu/Linux hoặc Python trên Windows.)*

   - Đầu ra trên màn hình: số bản ghi trước và sau làm sạch, số mẫu Train/Test, cùng các chỉ số Accuracy, Precision, Recall và F1-Score của 5 mô hình trên tập Test (`n = 181`).
   - Tệp sinh ra: `dataset_clean.csv` (905 dòng × 9 cột).

## 6. Dữ liệu và kết quả thực nghiệm

### 6.1. Dữ liệu và lược đồ Cross-OS

- Dữ liệu thô: 1.314 bản ghi (309 Linux, 1.005 Windows).
- Sau khử trùng lặp: xóa 409 bản ghi lặp do ACE kế thừa trên NTFS, còn 905 bản ghi sạch (309 Linux, 596 Windows), 0 giá trị thiếu.
- Phân bố nhãn: 843 hợp lệ (`label = 0`, 93,15%) và 62 dư thừa (`label = 1`, 6,85%; gồm 17 Linux và 45 Windows), tỉ lệ mất cân bằng khoảng 1 : 13,6.
- Chia tập phân tầng 80/20 (`seed = 42`): Train 724 mẫu (50 dư thừa, 674 hợp lệ), Test 181 mẫu (12 dư thừa, 169 hợp lệ; gồm 49 Linux và 132 Windows).

| Tên cột | Kiểu | Ý nghĩa |
| --- | --- | --- |
| os_type | Phân loại | Linux hoặc Windows |
| path | Chuỗi | Đường dẫn đầy đủ của tệp/thư mục |
| subject_type | Phân loại | Root_Admin, System_Service, Owner_User, Group, Everyone_Other |
| object_sensitivity | Phân loại | Low, Medium, High |
| perm_level | Số nguyên | 1: đọc/thực thi; 2: ghi/sửa; 3: Full Control / 777 / SUID |
| is_inherited | Nhị phân | 1: kế thừa từ thư mục cha; 0: gán trực tiếp |
| has_special_priv | Nhị phân | 1: có dấu hiệu đặc quyền rộng; 0: không |
| path_depth | Số nguyên | Độ sâu phân cấp thư mục |
| label | Nhị phân | 0: hợp lệ; 1: dư thừa |

### 6.2. Cấu hình và kết quả mô hình

CrossOS-GBDT sử dụng 10 đặc trưng (7 đặc trưng gốc và 3 đặc trưng tổ hợp), 40 vòng lặp boosting, tốc độ học `0,25`, trọng số lớp thiểu số `w_pos = 13,48`, giới hạn điểm `[-20, 20]` và ngưỡng phân loại `0,50`. Ở vòng 40, log-loss đạt `0,1147` (Train) và `0,1150` (Test), chênh lệch `0,0003`.

Kết quả trên cùng tập Test (`n = 181`) và kiểm chứng chéo 5-Fold (`n = 905`, mức ý nghĩa `α = 0,05`):

| Mô hình | Accuracy | Precision | Recall | F1 (Test) | F1 5-Fold CV (Mean ± SD) | Paired t-test (p) | McNemar (p) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CrossOS-GBDT (Đề xuất) | 100,00% | 100,00% | 100,00% | 100,00% | 100,00 ± 0,00% | Mốc so sánh | Mốc so sánh |
| Creeper: χ² + Jenks (Bài 5) | 100,00% | 100,00% | 100,00% | 100,00% | 99,13 ± 1,94% | 0,3739 | 1,0000 |
| Fuzzy Logic (Bài 7) | 98,90% | 100,00% | 83,33% | 90,91% | 92,17 ± 3,65% | 0,0087 | 0,0039 |
| Static POLP (Bài 9, 10) | 98,34% | 90,91% | 83,33% | 86,96% | 91,44 ± 5,04% | 0,0191 | 0,0020 |
| ARM Rules (Bài 1, 3) | 93,37% | 50,00% | 100,00% | 66,67% | 61,65 ± 3,76% | < 0,0001 | < 0,0001 |

Lưu ý khi đọc kết quả: do nhãn trong tập dữ liệu được gán theo luật khuyến nghị của CIS Benchmarks dựa trên các dấu hiệu như quyền ghi công cộng và SUID, đặc trưng `has_special_priv` có tương quan rất mạnh với nhãn (`r = 0,95`; toàn bộ 62 bản ghi dư thừa và 6 bản ghi hợp lệ có giá trị này bằng 1). Kết quả 100% cho thấy mô hình học lại chính xác luật gán nhãn và loại được 6 trường hợp cảnh báo nhầm, cần tiếp tục kiểm chứng trên dữ liệu doanh nghiệp có nhãn độc lập.

## 7. Tài nguyên minh họa và tài liệu tham khảo

Các hình ảnh (`Hình 1` đến `Hình 7`) và bảng biểu (`Bảng 1` đến `Bảng 16`) trình bày trong báo cáo `.docx` được lưu tương ứng trong thư mục `figures/` và `tables/` của repository này để đối chiếu:

- Hình 1: Phân bố nhãn theo hệ điều hành và theo nhóm chủ thể của quyền dư thừa.
- Hình 2: Ma trận tương quan giữa các đặc trưng (`n = 905`).
- Hình 3: Đường cong log-loss và F1 trên tập Train/Test theo số vòng boosting.
- Hình 4: Minh chứng chạy chương trình trên máy thật (PowerShell + WSL).
- Hình 5: Ma trận nhầm lẫn của CrossOS-GBDT trên tập Test (`n = 181`).
- Hình 6: Precision, Recall và F1 của 5 mô hình trên tập Test.
- Hình 7: F1 trung bình 5-Fold CV kèm độ lệch chuẩn.

Cơ sở lý thuyết và phương pháp đối chuẩn dựa trên 10 bài báo khoa học bình duyệt (ACM, IEEE, Elsevier, Springer; giai đoạn 2011–2024, đều có DOI) và bộ tiêu chuẩn CIS Benchmarks cho Microsoft Windows 11 và Ubuntu Linux (danh sách trích dẫn đầy đủ xem tại mục Tài liệu tham khảo trong báo cáo Word).

## 8. Bảo mật và lưu ý

- Repository được đặt ở chế độ Public để giảng viên truy cập và kiểm tra mã nguồn, tài nguyên.
- Repository không chứa mật khẩu, API key, token hay thông tin bí mật.
- Bốn mô hình đối chuẩn (Creeper, Fuzzy Logic, Static POLP, ARM Rules) là bản cài lại rút gọn theo ý tưởng mô tả trong các bài báo, không phải mã nguồn gốc của tác giả.
- Đề tài chỉ xét cấu hình phân quyền tĩnh trên hệ thống tệp (chưa xét Active Directory, sudoers, Linux Capabilities hay nhật ký sử dụng theo thời gian thực), phục vụ mục đích học tập và nghiên cứu.
