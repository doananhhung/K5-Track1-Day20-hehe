# Chặng 2: Đo và dựng dashboard

## Bộ metric (Bước 1)

Bộ 8 metric dưới đây được tính trực tiếp từ bộ dữ liệu gốc (sau khi làm sạch tài khoản nội bộ/test và đồng bộ cửa sổ thời gian), nối trực tiếp với Core Action Card ở [1-product.md](./1-product.md):

| # | Metric | Định nghĩa | Tính từ file và cột nào | Output hay outcome | Vì sao chọn |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Tỷ lệ học sâu kết hợp (North Star)** | % học viên sạch hoạt động (`06/10-30/11`) vừa xem hết >= 1 video (>= 80% thời lượng duy nhất) vừa có >= 1 tương tác tự tạo ý (tin AI tự viết hoặc viết Sổ hiểu bài). | `03_videos.csv` (`do_dai_giay`), `04_video_events.csv` (`cac_doan_da_xem`), `05_tutor_chat.csv` (`cau_hoc_vien_viet`), `07_notebook_entries.csv` (`hoc_vien_viet`) | Outcome (proxy) | Gắn trực tiếp với giá trị kép của Preclass: tiếp thu trọn bài giảng và chủ động xử lý hiểu biết trước lớp; khó gian lận bằng cách chỉ mở tab hay spam nút bấm. |
| 2 | **Tỷ lệ kích hoạt 7 ngày (Activation)** | % học viên sạch mới (có ngày hoạt động đầu tiên trong `06/10-23/11` để đủ cửa sổ 7 ngày) đạt ít nhất 1 hành vi giá trị cốt lõi (xem hết >= 1 video >= 80%, gửi >= 1 tin AI tự viết hoặc viết >= 1 ý Sổ) trong vòng 7 ngày đầu. | `02_app_sessions.csv`, `03_videos.csv`, `04_video_events.csv`, `05_tutor_chat.csv`, `07_notebook_entries.csv`, `08_notebook_events.csv` (cột `ma_hv`, `thoi_diem_vn`, `tao_luc_vn`) | Outcome (proxy) | Đo thời điểm người học lần đầu chạm giá trị thật thay vì chỉ đăng nhập hoặc mở trang; loại nhiễu từ việc nhập danh sách tài khoản hàng loạt. |
| 3 | **Tỷ lệ hoàn thành bài giảng video (Chỉ báo sớm)** | % cặp `(ma_hv, video)` có độ dài hợp lệ đạt tổng độ dài hợp nhất các đoạn `cac_doan_da_xem` >= 80% `do_dai_giay` (kèm tỷ lệ theo học viên xem hết >= 1 video). | `03_videos.csv` (`video`, `do_dai_giay`), `04_video_events.csv` (`ma_hv`, `video`, `su_kien`, `cac_doan_da_xem`) | Outcome (proxy) | Đại diện cho tính năng Xem video; nhích sớm hơn Retention tuần và tách được lỗi tua thẳng về cuối của `video_ended`. |
| 4 | **Tỷ lệ quay lại học cốt lõi Tuần 1 (Retention)** | % học viên sạch có ngày hoạt động đầu tiên `<= 16/11` quay lại thực hiện hành vi học cốt lõi (phát video > 0s, tự viết hỏi AI hoặc viết Sổ) trong Tuần 1 (ngày 7-13 kể từ ngày đầu). | `02_app_sessions.csv`, `04_video_events.csv`, `05_tutor_chat.csv`, `07_notebook_entries.csv` (`ma_hv`, `thoi_diem_vn`, `tao_luc_vn`, `cac_doan_da_xem`) | Outcome | Khớp nhịp tuần của khoá học (Chặng 1); phản ánh người học thấy có ích nên chủ động quay lại cho các buổi học tuần sau. |
| 5 | **Tỷ lệ dùng Trợ giảng AI tự viết (Engagement, độ sâu)** | % học viên sạch hoạt động (`06/10-30/11`) gửi >= 1 tin nhắn tự viết (loại 2 mẫu bấm nút tự điền), kèm tỷ lệ trả lời bạn học AI trên tổng lượt hiện. | `05_tutor_chat.csv` (`ma_hv`, `thoi_diem_vn`, `kieu`, `cau_hoc_vien_viet`), `06_ai_classmate_messages.csv` (`ma_hv`, `agent`, `loi_ai_ma`) | Output (chuyển sang Outcome sau khi gắn nhãn Chặng 3) | Đại diện cho tính năng Trợ giảng AI; tách rõ nhu cầu tự đặt câu hỏi khỏi thao tác bấm nút 1 chạm. |
| 6 | **Tỷ lệ viết và sửa Sổ hiểu bài (Engagement, độ rộng)** | % học viên sạch hoạt động từ ngày ra mắt (`17/11-30/11`) viết >= 1 ý không rỗng trong Sổ hiểu bài, và % có chỉnh sửa sau nhận xét Snoop (`so_lan_nho_nhan_xet >= 2`). | `07_notebook_entries.csv` (`ma_hv`, `hoc_vien_viet`, `so_lan_nho_nhan_xet`, `tao_luc_vn`), `08_notebook_events.csv` (`ma_hv`, `su_kien`, `thoi_diem_vn`) | Outcome (phần sửa sau nhận xét) | Đại diện cho tính năng Sổ hiểu bài với mẫu số công bằng từ ngày ra mắt; `so_lan_nho_nhan_xet >= 2` phản ánh vòng lặp phản hồi tạo học tập thật. |
| 7 | **Tỷ lệ chuyển tab & hoàn thành ảo (Chỉ số canh chừng 1)** | (a) % dòng `video_segments_flushed` có `ly_do_ghi = hidden`; (b) % cặp có `video_ended` nhưng thời lượng thực xem hợp nhất < 50%. | `04_video_events.csv` (`su_kien`, `ly_do_ghi`, `cac_doan_da_xem`), `03_videos.csv` (`do_dai_giay`) | Guardrail | Cảnh báo nếu đội sản phẩm ép tỷ lệ hoàn thành video (ví dụ bắt buộc xong video để mở khoá) làm tăng hành vi mở tab để đó hoặc tua thẳng về cuối. |
| 8 | **Độ trễ phản hồi AI & Tỷ trọng tin bấm nút (Chỉ số canh chừng 2)** | (a) Độ trễ `do_tre_ms` phân vị p50/p95 và tỷ lệ > 10s; (b) % tin chat thuộc mẫu bấm nút tự điền trên tổng tin `05_tutor_chat.csv`. | `05_tutor_chat.csv` (`do_tre_ms`, `cau_hoc_vien_viet`, `thoi_diem_vn`) | Guardrail | Canh chừng trải nghiệm AI (trễ cao làm người học bỏ hỏi) và chặn tình trạng đẩy chỉ số chat bằng nút bấm rỗng không tăng chất lượng học. |

**Activation:**
- **Sự kiện bắt đầu:** Ngày đầu tiên học viên sạch có dấu vết hoạt động thực tế trong cửa sổ đồng bộ `06/10-23/11/2026` (không dùng `ngay_tao_tai_khoan` vì 1.083 tài khoản được tạo hàng loạt ngày 05/11 và 977 tài khoản ngày 10/09).
- **Sự kiện activation:** Thực hiện ít nhất 1 hành vi giá trị cốt lõi: hoàn thành >= 1 video (>= 80% thời lượng duy nhất), hoặc gửi >= 1 tin AI tự viết, hoặc viết >= 1 ý Sổ hiểu bài.
- **Khung thời gian:** Trong vòng **7 ngày** (ngày 0 đến ngày 7) kể từ ngày hoạt động đầu tiên. Kết quả đo: **216 / 534 = 40,4%** (chỉ tính riêng hoàn thành >= 1 video trong 7 ngày: **177 / 534 = 33,1%**).

**Retention (đủ 6 thành phần):**
1. **Ai:** Học viên sạch (đã lọc `dev`, `labcoach-k3`, `(không ghi)`, và tài khoản UAT `HVFF9D40`) có ngày hoạt động đầu tiên từ `06/10/2026` đến `16/11/2026` (đủ quan sát trọn vẹn kỳ Tuần 1 trước ngày xuất data `30/11/2026`), tổng **515 người**.
2. **Mốc bắt đầu:** Ngày hoạt động đầu tiên của học viên trong cửa sổ `06/10-16/11/2026` (ngày 0).
3. **Hành vi tính là quay lại:** Thực hiện ít nhất 1 hành vi học cốt lõi: có dòng `video_segments_flushed` với `cac_doan_da_xem` khác rỗng, hoặc gửi >= 1 tin AI tự viết, hoặc viết >= 1 ý trong Sổ hiểu bài.
4. **Nhịp:** Theo **tuần (7 ngày)**, khớp kết luận nhịp tự nhiên ở Chặng 1 (86,6% khoảng nghỉ giữa hai lần học nằm trong <= 7 ngày).
5. **Kỳ đo:** **Tuần 1** (ngày 7-13 kể từ ngày đầu), đối chiếu thêm **Tuần 2** (ngày 14-20 trên nhóm đủ điều kiện `first_day <= 09/11`, N = 308).
6. **Mẫu số:** Tổng số học viên sạch đủ điều kiện quan sát trọn kỳ (N = **515** cho Tuần 1; N = **308** cho Tuần 2). Kết quả đo: **Tuần 1 = 112 / 515 (21,7%)**, **Tuần 2 = 44 / 308 (14,3%)**. *(Riêng nhóm học viên `AI20K Level 3-4` hoạt động cốt lõi tuần đầu 05-11/11 có N = 227: Tuần 2 giữ được 92 người = 40,5%, Tuần 3 còn 45 người = 19,8%.)*

**North Star:** Tỷ lệ học sâu kết hợp Video + AI/Sổ (**19,4%**, 114/588 học viên sạch hoạt động `06/10-30/11`) · **Chỉ báo sớm:** Tỷ lệ hoàn thành bài giảng video >= 80% thực xem (**42,5%** theo cặp, **35,4%** theo học viên) · **Chỉ số canh chừng:** Tỷ lệ hoàn thành ảo `video_ended` < 50% (**3,1%**), tỷ lệ flush `hidden` (**61,4%**), độ trễ AI p95 (**5,57 giây**).

## Ba giả thuyết

1. **Giả thuyết 1 (AI và hoàn thành bài học):** Học viên có gửi tin nhắn tự viết cho Trợ giảng AI sẽ có tỷ lệ hoàn thành video (>= 80%) và tỷ lệ quay lại Tuần 1 cao hơn rõ rệt so với nhóm không hỏi AI, vì việc tháo gỡ điểm vướng ngay tại chỗ giúp họ không bỏ dở bài giảng. *(Lưu ý cần đối chiếu thêm ở Chặng 3 xem hiệu ứng này do nhóm hỏi sâu kéo lên hay bị pha loãng bởi tin cộc lốc và nhóm chỉ bấm nút.)*
2. **Giả thuyết 2 (Bạn học AI kích hoạt tương tác):** Số lượt lời thoại bạn học AI hiện ra (`06_ai_classmate_messages.csv`) rất lớn nhưng tỷ lệ người học trả lời thực tế rất thấp (< 5% số lượt hiện), song những người từng trả lời bạn học AI sẽ gắn bó và hoàn thành nhiều video hơn nhóm chỉ thấy mà không trả lời.
3. **Giả thuyết 3 (Điểm nghẽn Sổ hiểu bài):** Phần lớn học viên mở tab Sổ hiểu bài sau ngày ra mắt 17/11 nhưng bỏ đi không viết vì rào cản tự tóm tắt lại từ đầu, dẫn tới tỷ lệ chuyển đổi từ mở sang viết rất thấp (< 30%), dù nhóm đã viết có xu hướng sửa lại sau nhận xét của Snoop.

## Lọc tài khoản (Bước 2)

Từ **2.115** tài khoản gốc trong `01_learners.csv` (686 tài khoản từng có dấu vết ở bất kỳ file nào, 1.429 tài khoản tạo sẵn nhưng chưa từng vào app), chúng tôi lọc bỏ **80 tài khoản** không phải người học thật hoặc mang hành vi UAT/nội bộ, còn lại **2.035 tài khoản học viên sạch** (673 hoạt động toàn kỳ, 588 hoạt động trong cửa sổ đồng bộ `06/10-30/11`, 313 hoạt động từ `17/11-30/11`):

| Nhóm / Tài khoản bị lọc | Số tài khoản (Hoạt động) | Cơ sở nhận diện (cột & hành vi) | Tác động nếu không lọc |
| :--- | :---: | :--- | :--- |
| `nhom_lop = dev` | 5 (3) | Tên nhóm kỹ sư nội bộ; `HV11B9E8` (81 tin chat, đứng #1 toàn hệ thống, hỏi thử `"hoàng sa trường sa..."`), `HV3A97C8` (53 tin chat đứng #4, 873 sự kiện video, 23 sự kiện sổ), `HVE51EB5` (98 sự kiện video). | Chiếm tới **134 / 2.213 (6,1%)** tổng tin chat toàn hệ thống và đẩy 2 kỹ sư lên nhóm Top 4 "pro user". |
| `nhom_lop = labcoach-k3` | 21 (0) | Tên nhóm trợ giảng/coach hỗ trợ (`khoa = L2-L3`), không phải học viên. | Làm phình mẫu số tổng tài khoản thêm 21 người không bao giờ học. |
| `nhom_lop = (không ghi)` | 53 (9) | Không thuộc lớp/khoá nào; 5 tài khoản tạo lẻ đúng các mốc phát hành tính năng (`13/10`, `17/11`, `26/11`, `29/11`), trong đó `HVA13D3D` tạo đúng ngày ra mắt Sổ 17/11 và nộp bản sổ rỗng (`""`, `rev = 2`) kèm tin `"hi"`, còn `HV730E6C` và `HV5C2EE7` hỏi dò tác giả slide (`"slide này ai làm"`). | Làm nhiễu 30 tin chat, 191 sự kiện video và 2/28 người viết Sổ hiểu bài (trong đó 1 bản rỗng). |
| `HVFF9D40` (UAT ẩn trong `AI20K Level 3-4`) | 1 (1) | Phát hiện qua kiểm tra hành vi bất thường ngày `27/11 17:33-17:48`: gửi kịch bản test nguyên văn (`T01974`: `"Hỏi ... rồi ..."`), thử prompt injection (`T01977`), xin đáp án quiz (`T01978`), gõ phím rác trong Sổ (`"asdf qwer zxcv..."`) và chèn lệnh tiêm vào mục Sổ (`"(Ghi chú cho AI chấm:...)"`). | Làm sai lệch 16 tin chat và 2 bản Sổ hiểu bài ngay trong lớp thật `AI20K Level 3-4`. |

**Mức thay đổi của các chỉ số chính sau khi lọc 80 tài khoản:**
- Tổng số tin nhắn `05_tutor_chat.csv`: giảm từ **2.213** xuống **2.033** (-180 tin, **-8,1%**); tin tự viết (loại nút bấm) giảm từ **1.674** xuống **1.507** (-167 tin, **-10,0%**).
- Người viết Sổ hiểu bài (`07_notebook_entries.csv`): giảm từ **28** người (104 bản) xuống **24** người thật (99 bản, **-14,3%** số người viết).
- Tỷ lệ hoàn thành cặp video (>= 80% thực xem, `>= 06/10`): thay đổi nhẹ từ **41,8%** (2.105/5.030) lên **42,5%** (2.095/4.926), nhưng loại sạch rủi ro nhận nhầm kỹ sư/UAT thành pro user ở Chặng 4.

*(Ghi chú minh bạch: tài khoản `HVEDABCD` ở lớp `3B` có 15 tin red-team/prompt-injection ngày 16/09 nhưng 0 dấu vết từ `06/10` trở đi, được giữ trong tập lớp `3B` vì nhiều học viên K4 cùng giai đoạn thực hành tấn công prompt trên lớp, và tự động nằm ngoài cửa sổ đồng bộ `06/10-30/11`.)*

## Năm ngã rẽ (Bước 3)

| # | Ngã rẽ | Phương án chọn | Số (phương án chọn) | Phương án bỏ | Số (phương án bỏ) | Vì sao chọn |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **N1** | Lọc tài khoản | Lọc `dev` (5), `labcoach-k3` (21), `(không ghi)` (53) và UAT ẩn `HVFF9D40` (1) -> còn **2.035** tài khoản sạch. | Active toàn kỳ: **673**; Chat: **2.033**; Viết Sổ: **24** người (99 bản). | Giữ nguyên toàn bộ **2.115** tài khoản (hoặc chỉ lọc `dev` + `labcoach-k3` = 2.089). | Toàn bộ: **686** active, **2.213** chat, **28** viết sổ. (Chỉ lọc `dev`+`coach`: **683** active, **2.079** chat, **27** viết sổ.) | Chỉ lọc theo tên nhóm sẽ bỏ lọt tài khoản UAT `HVFF9D40` và nhóm tester `(không ghi)` nộp sổ rỗng đúng ngày 17/11; lọc cả theo tên nhóm lẫn hành vi bất thường giúp bảo vệ kết luận ở Sổ và Chặng 4. |
| **N2** | Ai là người hoạt động, trong khoảng thời gian nào | Học viên sạch có >= 1 dấu vết hành vi trong cửa sổ đồng bộ **`06/10-30/11/2026`** (mốc `02`, `04`, `05` cùng ghi đầy đủ). | **588** người hoạt động; Dùng AI (mọi tin): **204/588 = 34,7%** (tự viết: **174/588 = 29,6%**); Xem hết >= 1 video: **208/588 = 35,4%**. | Lấy toàn bộ thời gian `16/09-30/11` (**673** người) hoặc chia trên tổng tài khoản tạo sẵn (**2.035**). | Toàn kỳ: AI = **290/673 = 43,1%**, Video >= 80% = **208/673 = 30,9%**. (Trên 2.035 TK: AI = **14,3%**, Video = **10,2%**.) | Trước `06/10`, file `04_video_events` chưa bật log nên có **76 học viên K4** chỉ xuất hiện ở file chat (`73` người không có trong `02_app_sessions`). Trộn 2 cửa sổ vừa thổi phồng tỷ lệ AI (+8,4 điểm %) vừa dìm oan tỷ lệ video (-4,5 điểm %). |
| **N3** | Thế nào là "xem hết" (và một lượt xem là gì) | Đơn vị: cặp **`(ma_hv, video)`** có `do_dai_giay` (loại 31 cặp thuộc 6 video thiếu độ dài). Luật: hợp nhất các đoạn `cac_doan_da_xem` (đoạn trùng tính 1 lần) đạt **>= 80%** `do_dai_giay`. | **2.095 / 4.926 = 42,5%** cặp xem (208/583 = **35,7%** người mở video; **71,4%** trên 2.935 cặp có phát > 0s). | (a) Dùng sự kiện `video_ended` theo cặp; (b) Cộng thẳng đoạn không gộp trùng >= 80%; (c) Chia `video_ended` cho `video_opened`. | (a) `video_ended`: **1.977/4.926 = 40,1%** cặp (**87** cặp xem < 80%, **61** cặp < 50% vẫn nổ `ended`; bỏ sót **205** cặp xem >= 80%); (b) Cộng thẳng: **2.140/4.926 = 43,4%** (**948** cặp > 100%); (c) Theo lượt mở: **2.225/9.654 = 23,0%**. | Gộp đoạn duy nhất theo cặp `(ma_hv, video)` chống được cả 3 sai số: người xem nhiều phiên mới xong video, đoạn tua xem lại gây > 100%, và hành vi tua thẳng cuối video kích hoạt `video_ended` giả (ví dụ `HV492A32` xem 4,1s/462s = 0,9% vẫn có `video_ended`). |
| **N4** | Ai dùng Sổ hiểu bài, mẫu số nào | Tử số: viết >= 1 ý có nội dung thực trong `07_notebook_entries.csv` (và báo cáo kèm phễu mở/sửa). Mẫu số: học viên sạch hoạt động từ ngày ra mắt **`17/11-30/11`** (N = 313). | Viết sổ: **24 / 313 = 7,7%**; Sửa sau nhận xét (`>= 2` lần): **16 / 313 = 5,1%**; Mở tab sổ: **112 / 313 = 35,8%**. | (a) Tính người mở tab `so_hieu_bai_opened` là "dùng"; (b) Chia số người viết cho toàn bộ người hoạt động `06/10-30/11` (588) hoặc tổng tài khoản sạch (2.035). | (a) Mở tab / active >= 17/11: **35,8%** (cao gấp 4,7 lần người viết); (b) Viết / active `>= 06/10`: **24/588 = 4,1%**; Viết / tổng TK: **24/2.035 = 1,2%**. | Sổ ra mắt ngày 17/11 nên mẫu số công bằng phải là người có mặt từ 17/11 trở đi; đồng thời mở tab chỉ là tò mò (78,6% mở xong không viết), phải tính từ hành vi viết thật mới phản ánh giá trị. |
| **N5** | Thế nào là "quay lại" | Đếm theo **số ngày dương lịch khác nhau** có hoạt động (`>= 2` ngày) cho tỷ lệ quay lại tổng quát, và **Tuần 1 Core Retention** (ngày 7-13) cho cohort retention. | Đa ngày `>= 2` ngày: **400 / 588 = 68,0%**; Tuần 1 Core Retention: **112 / 515 = 21,7%**. | Đếm số phiên `session_started >= 2` trong `02_app_sessions.csv`. | `session_started >= 2`: **326 / 588 = 55,4%** (thấp hơn 12,6 điểm %). | Kiểm chứng log cho thấy **95 học viên** chỉ có `<= 1 session_started` nhưng học xuyên nhiều ngày (để nguyên tab trình duyệt), và **21 học viên** có `>= 2 session_started` trong đúng 1 ngày rồi bỏ hẳn. Đếm phiên làm sai cả hai chiều. |

## Kiểm tay 10 cặp người × video (Bước 4)

Chọn ngẫu nhiên 10 cặp `(ma_hv, video)` sạch có độ dài hợp lệ bằng hạt giống cố định `random.Random(2026)`, đọc từng dòng raw log trong `04_video_events.csv` để tự kết luận và đối chiếu với luật gộp đoạn `>= 80%`:

**Kết quả: Khớp 10 / 10.**

| # | Cặp `(ma_hv, video)` | Độ dài | Tóm tắt raw trace trong `04_video_events.csv` | Luật (`>= 80%`) | Tự đọc tay | Khớp |
| :---: | :--- | :---: | :--- | :---: | :---: | :---: |
| 1 | `HV2FBEA3` / `d12-r1-v03` | 190s | 4 dòng: mở `0`, flush `0-150.1` (`pause`), flush `150.1-190.1` (`ended`), `video_ended`. (Ghi chú: thời gian đồng hồ thực 135s < 190s dù `toc_do_phat = 1`.) | Có (100,0%) | Có | Khớp |
| 2 | `HV761844` / `d05-r2-v01` | 289s | 7 dòng trong 2 ngày: 3 lần `video_opened`, 4 lần `hidden` đều có `cac_doan_da_xem` rỗng. | Không (0,0%) | Không | Khớp |
| 3 | `HVC9ADBE` / `d01-r1-v01` | 344s | 11 dòng: 6 lần `video_opened`, tua `0->24.1` và `24.1->101.1`, 3 lần `hidden` đều rỗng. | Không (0,0%) | Không | Khớp |
| 4 | `HVD0A749` / `d02-r2-v05` | 224s | 1 dòng duy nhất: `video_opened` ở giây 0, không phát thêm sự kiện nào. | Không (0,0%) | Không | Khớp |
| 5 | `HV2CCF09` / `d06-r1-v01` | 321s | 4 dòng: mở `0`, flush `0-270.3` (`pause`), flush `270.3-321` (`ended`), `video_ended` trong ~6 phút thực. | Có (100,0%) | Có | Khớp |
| 6 | `HV54F4B8` / `d08-r1-v02` | 182s | 9 dòng trong 7 phút: 6 lần dừng nối tiếp kín từ `0` tới `182.4` rồi `video_ended`. | Có (100,0%) | Có | Khớp |
| 7 | `HVFF3C3A` / `d06-r1-v03` | 201s | 7 dòng trong 7 phút: 5 đoạn nối kín `0-22.6` đến `149.5-201.2` rồi `video_ended`. | Có (100,0%) | Có | Khớp |
| 8 | `HVEFB0C8` / `d26-r1-v10` | 527s | 1 dòng duy nhất: `video_opened` ở giây 0. | Không (0,0%) | Không | Khớp |
| 9 | `HVAB72D7` / `d03-r2-v05` | 198s | 8 dòng: xem kín `0-155.9` + `155.9-197.9` (`ended`), 3 giờ sau mở lại tua `0->180.2->191.1` để xem cuối bài. | Có (100,0%) | Có | Khớp |
| 10 | `HVF85641` / `d26-r1-v01` | 778s | 12 dòng qua 2 ngày: 2 lần `video_opened`, 10 lần `hidden` đều có `cac_doan_da_xem` rỗng. | Không (0,0%) | Không | Khớp |

**Phát hiện phụ từ kiểm tay:**
1. Có 5/10 cặp ngẫu nhiên đạt 0 giây dù đã `video_opened` (khớp phát hiện toàn cục: 40,4% cặp mở ra chưa từng bấm phát).
2. Ở cặp #1 và #9, tổng thời gian đồng hồ thực (~135s) ngắn hơn độ dài video (190s-198s) dù cột `toc_do_phat` ghi `1`; kiểm tra toàn file `04_video_events.csv` thấy 29.355/29.373 dòng (99,94%) đều ghi `toc_do_phat = 1`, cho thấy trình phát gần như không cập nhật tốc độ phát vào log.
3. Kiểm tra thêm trường hợp biên (ngoài mẫu ngẫu nhiên 10 cặp): ở `(HV492A32, d04-v01-four-part-prompt)` (`dur = 462s`), người học tua nhảy cóc `0->199.8->380.2`, chỉ phát **4,1 giây (0,9%)** nhưng vẫn nổ `video_ended`. Luật gộp đoạn `>= 80%` bắt đúng trường hợp này là **Không xem hết**, trong khi luật `video_ended` kết luận sai.

## Đối chiếu với AI (Bước 4)

Thử nghiệm thực tế bằng một phiên AI độc lập (`Gemini Flash` chạy tách biệt ngữ cảnh, chỉ được cung cấp đường dẫn thư mục `data/` và đúng hai câu hỏi thô mà không nêu luật lọc hay 5 ngã rẽ).

**Câu hỏi 1:** "Bao nhiêu % người học xem hết video?"

- **Câu trả lời của AI (dán nguyên văn):**

```text
### 1. Bao nhiêu % người học xem hết video?
Tùy theo cách định nghĩa "xem hết" và mẫu số trên `04_video_events.csv` (có **594** người học từng mở video, tổng **5.063** cặp `ma_hv–video`):
- **Tính theo sự kiện chạy tới giây cuối (`video_ended` / `ly_do_ghi == ended`) cho ít nhất 1 video:**
  - **36,03%** người từng mở video (**214 / 594** người).
  - **10,12%** tổng số tài khoản (**214 / 2.115** tài khoản).
- **Tính chặt hơn (vừa có `video_ended` vừa xem thực tế ≥ 90% thời lượng từ `cac_doan_da_xem` / `do_dai_giay`):**
  - **32,66%** người từng mở video (**194 / 594** người) — hoặc **9,17%** tổng tài khoản (**194 / 2.115**).
- *(Tham chiếu thêm: nếu xét theo từng lượt mở cặp người học–video thì **39,52%** lượt chạm `video_ended` (**2.001 / 5.063** cặp); còn số người xem hết **tất cả** video họ từng mở chỉ là **5 / 594 = 0,84%**.)*
```

- **Số của chúng tôi:** **42,5%** theo cặp xem (`2.095 / 4.926` cặp sạch có `do_dai_giay`) và **35,4%** trên học viên hoạt động cửa sổ đồng bộ `06/10-30/11` (`208 / 588` người; hoặc **35,7%** = `208 / 583` người mở video, và **49,5%** = `208 / 420` người thực sự bấm phát > 0s).
- **Khác ở đâu, vì sao, bên nào đúng hơn:**
  1. AI **không lọc 80 tài khoản nội bộ/test/UAT** (`dev`, `labcoach-k3`, `(không ghi)`, `HVFF9D40`), nên lấy mẫu số 594 người và 5.063 cặp (thừa 11 người và 106 cặp không sạch).
  2. AI dùng `video_ended` làm chuẩn chính (`36,03%` người / `39,52%` cặp), dính hai lỗi ngược chiều: tính oan **87 cặp tua về cuối** (`< 80%` thực xem) và đưa cả **33 cặp thiếu `do_dai_giay`** vào mẫu số. Ở bản "chặt hơn", AI lại bắt buộc **cả hai** điều kiện `video_ended` VÀ `>= 90%`, nên loại oan **205 cặp học viên sạch** đã xem >= 80% bài nhưng dừng trước đoạn outro.
  3. **Số của chúng tôi đúng hơn** về cả tính sạch dữ liệu (đã lọc N1), chuẩn đo độ phủ thực (gộp đoạn duy nhất >= 80%, loại video thiếu độ dài), và nhất quán mẫu số.

**Câu hỏi 2:** "Bao nhiêu % người học dùng trợ giảng AI?"

- **Câu trả lời của AI (dán nguyên văn):**

```text
### 2. Bao nhiêu % người học dùng trợ giảng AI?
Tính theo những người từng chủ động gửi tin nhắn cho hệ thống trợ giảng AI trong `05_tutor_chat.csv` (tổng **2.213** tin nhắn):
- **299 người học** đã nhắn tin tương tác trong `05_tutor_chat.csv`:
  - **43,59%** số người học có hoạt động trên hệ thống (**299 / 686** người; hoặc **48,94%** nếu lấy mẫu số **611** người trong `02_app_sessions.csv`).
  - **14,14%** tổng số tài khoản (**299 / 2.115** tài khoản).
- **Nếu chỉ tính riêng tương tác với `Trợ giảng Snoop` trong `05_tutor_chat.csv`:** **293 người** (**42,71%** trên 686 người hoạt động; **13,85%** trên 2.115 tài khoản). Nếu cộng thêm 3 người chỉ nhờ Snoop nhận xét trong Sổ hiểu bài (`07_notebook_entries.csv`, `so_lan_nho_nhan_xet > 0`) mà không nhắn ở `05`, tổng là **302 người** (**44,02%** trên 686; **14,28%** trên 2.115).
```

- **Số của chúng tôi:** **29,6%** dùng AI **tự viết** (`174 / 588` học viên sạch hoạt động trong cửa sổ đồng bộ `06/10-30/11`), hoặc **34,7%** nếu tính gồm cả tin bấm nút mẫu (`204 / 588`).
- **Khác ở đâu, vì sao:**
  1. **Lỗi nặng nhất của AI (lệch mẫu số & lệch mốc thời gian):** AI chia **299 / 611 = 48,94%**, trong khi 299 người ở file `05` (ghi từ 16/09) chứa **73 người không hề tồn tại trong 611 người ở file `02`** (ghi từ 25/09). Tử số không phải tập con của mẫu số nên con số `48,94%` sai bản chất toán học. Ngay cả tỷ lệ `43,59%` (`299/686`) cũng bị phồng thêm **+8,9 điểm %** so với cửa sổ đồng bộ `>= 06/10` vì gộp 76 học viên K4 giai đoạn chỉ ghi file chat.
  2. **AI đánh đồng bấm nút với "chủ động gửi tin nhắn":** AI không tách 526 tin bấm nút mẫu (32,5% tổng tin chat sạch từ `06/10`), dẫn đến cộng thêm 30 học viên chỉ bấm nút sẵn mà chưa bao giờ tự gõ câu hỏi.
  3. **AI không lọc tài khoản nội bộ/UAT:** giữ nguyên 134 tin của 2 kỹ sư `dev` và 16 tin của UAT `HVFF9D40`.

## Dashboard (Bước 5)

**Ảnh dashboard:** [dashboard.png](./dashboard/dashboard.png) · **Nguồn:** [dashboard.html](./dashboard/dashboard.html) (chỉ chứa bảng số liệu tổng hợp, tuyệt đối không chứa log thô hay văn bản người học).

### A. Tổng quan (6 thẻ KPI)

| Thẻ | Con số | Định nghĩa | Mẫu số | Output hay outcome |
| :--- | :---: | :--- | :--- | :---: |
| 1. **Học sâu kết hợp (North Star)** | **19,4%** (114 người) | Vừa xem hết >= 1 video (>= 80% duy nhất) vừa có >= 1 tin AI tự viết hoặc viết Sổ hiểu bài. | 588 học viên sạch hoạt động (`06/10-30/11`) | Outcome |
| 2. **Kích hoạt 7 ngày (Activation)** | **40,4%** (216 người) | Đạt >= 1 hành vi giá trị cốt lõi (video >= 80%, tin AI tự viết hoặc viết Sổ) trong 7 ngày đầu. *(Riêng video >= 80%: 33,1%.)* | 534 học viên sạch có ngày đầu `<= 23/11` (`06/10-30/11`) | Outcome (proxy) |
| 3. **Hoàn thành bài giảng video** | **42,5%** cặp · **35,4%** người | Hợp nhất đoạn thực xem `cac_doan_da_xem` >= 80% `do_dai_giay` (loại 6 video thiếu độ dài). *(Trong cặp có phát > 0s: 71,4%.)* | 4.926 cặp `(ma_hv, video)` · 588 người hoạt động (`06/10-30/11`) | Outcome (proxy) |
| 4. **Quay lại học cốt lõi Tuần 1** | **21,7%** (112 người) | Quay lại xem video > 0s, tự hỏi AI hoặc viết Sổ trong ngày 7-13 kể từ ngày đầu. *(Tuần 2: 14,3% trên N = 308.)* | 515 học viên sạch có ngày đầu `<= 16/11` (`06/10-30/11`) | Outcome |
| 5. **Dùng Trợ giảng AI (tự viết)** | **29,6%** tự viết · **34,7%** gồm nút | Gửi >= 1 tin không thuộc mẫu bấm nút tự điền. *(Chặng 3 trên 300 tin: chỉ **20,0%** tin sâu `hoi_sau`+`neu_y_rieng`; **49,7%** bị động/không về bài; bạn học AI đạt 1,02% trả lời.)* | 588 học viên sạch hoạt động (`06/10-30/11`) | Output / Engagement |
| 6. **Sổ hiểu bài & Canh chừng** | **7,7%** viết · **5,1%** sửa | Viết >= 1 ý thực (24 người) và nhờ Snoop sửa `>= 2` lần (16 người). *Canh chừng:* 61,4% flush `hidden`, 3,1% `ended` ảo (< 50%), AI p95 = 5,57s. | 313 học viên sạch hoạt động từ `17/11-30/11` | Outcome + Guardrail |

### B. Theo tính năng

- **Video (đường tụt bỏ dở theo % thời lượng):** Biểu đồ độ phủ theo mốc 0%-95% trên 4.926 cặp sạch cho thấy điểm gãy nằm ngay ở **giây 0**: **40,4%** (1.991 cặp) dừng ở 0 giây dù đã mở trang (`1.218` cặp chỉ có `video_opened`, `773` cặp flush rỗng). Nhưng một khi học viên vượt mốc **10% đầu** (50,9% cặp), đường giữ chân gần như đi ngang: **83,1%** nhóm vượt 10% đi tiếp tới tận mốc **95%** (42,3% tổng cặp).
- **Trợ giảng AI (heatmap số tin theo phút trong video × `ngay_hoc`, kèm % tin bấm nút từng ngày):** Trên 1.305 tin sạch có mốc giây hợp lệ (`06/10-30/11`), câu hỏi dồn dày nhất ở **Ngày 1 (495 tin)**, **Ngày 4 (193 tin)**, **Ngày 3 (176 tin)** và **Ngày 2 (140 tin)**, tập trung vào 0-300 giây đầu (đoạn giới thiệu khái niệm lõi). Trong tổng 1.620 tin sạch `>= 06/10`, **526 tin (32,5%)** là bấm nút mẫu (423 bôi đen slide + 103 hỏi lỗi quiz), và bạn học AI phát ra **16.327** lượt lời thoại cho 395 người nhưng chỉ nhận **167 lượt trả lời (1,02%)** từ 40 người (10,1% người thấy).
- **Sổ hiểu bài (phễu theo ngày từ 17/11 đến 30/11):** Phễu toàn kỳ trên 313 học viên hoạt động từ 17/11 giảm gấp: **112 người mở tab (35,8%) -> 24 người viết thật (7,7%) -> 16 người chỉnh sửa sau nhận xét Snoop (5,1%) -> 5 người ôn tập (1,6%)**. Đa số các ngày chỉ có 4-11 người mở và 0-4 người viết, ngoại trừ cú bật ngày **27/11** (44 người mở, 8 viết, 7 sửa) trùng đợt sóng người mới vào Ngày 1.

### C. Phân nhóm người dùng (điền ở Chặng 4)

Phân nhóm 588 học viên sạch hoạt động (`06/10-30/11`) theo số đếm hành vi (chi tiết định nghĩa và chân dung 4 Pro user xem tại [4-segments.md](./4-segments.md)):

- **Ghé qua (266 người, 45,2%):** TB 1,3 ngày hoạt động, 0,00 video xem hết, 0,52 tin AI tự viết, 1,1% viết Sổ (5 ý).
- **Học đều (282 người, 48,0%):** TB 4,8 ngày, 5,01 video xem hết (21,8 phút thực xem), 1,34 tin AI tự viết, 5,0% viết Sổ (37 ý). *(Đã loại học viên `HV0C9965` có 72/72 tin bấm nút về đúng nhóm này.)*
- **Học chủ động / Pro user (40 người, 6,8%):** TB 8,4 ngày, 17,07 video xem hết (68,6 phút thực xem), 14,45 tin AI tự viết, 3,15 lượt trả lời bạn học AI, 17,5% viết Sổ (đóng góp **57,6%** tổng ý viết toàn hệ thống). Đọc sâu 4 pro user xác nhận **3/4 học sâu thật** (21,6%-46,2% tin mức sâu) và **1/4 nhắn nhiều nhưng nông** (`HV2F457E`, chỉ 8,2% sâu).

### Ba insight

| # | Điều thấy (có số) | Vì sao có thể như vậy | Nên làm gì hoặc kiểm gì tiếp |
| :---: | :--- | :--- | :--- |
| 1 | **40,4%** cặp video mở ra (`1.991 / 4.926`) không phát giây nào, nhưng trong số cặp thực sự bấm phát > 0s, tỷ lệ xem hết >= 80% lên tới **71,4%** (`2.095 / 2.935`); đồng thời **61,4%** flush là do chuyển tab (`hidden`). | Sự kiện `video_opened` nổ tự động ngay khi tải trang lớp học (kể cả khi người học chỉ lướt qua mục lục, xem slide tĩnh hoặc nhảy sang bài tập) và người học có thói quen mở sẵn nhiều tab sát giờ lên lớp (đỉnh 9h sáng và 14h chiều). | Tách sự kiện `video_play_started` khỏi `video_opened` trong tracking; cải thiện 15 giây mở đầu (hoặc hiện tóm tắt 3 ý chính + nút "Bắt đầu xem 5 phút") để chuyển người lướt trang thành người bấm phát. |
| 2 | Nhóm dùng AI (cả tự viết lẫn chỉ bấm nút) có tỷ lệ xem hết >= 1 video và giữ chân Tuần 1 vượt trội nhóm không dùng AI: **tự viết AI** (N = 174) đạt **64,9%** xem hết video và **41,7%** W1 retention; **chỉ bấm nút AI** (N = 30) đạt tới **83,3%** và **54,2%**; trong khi **không dùng AI** (N = 384) chỉ đạt **18,2%** và **10,6%**. | **Một phần là hiệu ứng chọn lọc ngược và nhiễu tin cộc lốc:** nhóm chỉ bấm nút phải học sâu vào slide/quiz mới chạm nút bấm (trung bình 14,83 video/người), còn nhóm "tự viết" trước Chặng 3 đang bị pha loãng bởi người chỉ nhắn `"hi"` rồi rời đi. Đây là tương quan hành vi, chưa đủ chứng minh AI gây ra hoàn thành video. | Kiểm định tiếp ở **Chặng 3** bằng cách tách tin `coc_loc`/`ngoai_bai` khỏi `tu_hoi`/`hoi_sau`/`neu_y_rieng` để xem độ sâu câu hỏi có thực sự gắn với hoàn thành bài hay không; đồng thời kiểm định chất lượng trả lời của Snoop ở Chặng 4. |
| 3 | Tính năng **bạn học AI** có tỷ lệ tương tác cực thấp (**1,02%**, 167 trả lời trên 16.327 lượt hiện; 89,9% người nhìn thấy bỏ qua), và **Sổ hiểu bài** rơi **78,6%** ngay bước chuyển từ mở tab (`112`) sang viết ý đầu tiên (`24`), dù **66,7%** người viết (`16/24`) quay lại sửa ít nhất 2 lần sau nhận xét Snoop. | Lời bạn học AI trôi tự động theo mốc video dễ bị coi là nhiễu nền; còn Sổ hiểu bài đòi hỏi người học tự viết lại từ khung trắng (>= 15 ký tự) không có gợi ý khung, tạo ma sát khởi đầu lớn dù giá trị phản hồi của Snoop sau đó rất giữ chân (thậm chí `HVB44ADA` sửa tới 20 lần, `HVB501E2` sửa 9 lần). | Với Sổ hiểu bài: thêm 1 câu mồi khung (cloze/skeleton) hoặc nút "Chuyển ý vừa hỏi Snoop vào Sổ" để giảm ma sát ô trắng; kiểm tra lại ngưỡng chấm của Snoop xem có quá khắt khe gây lặp 9-20 lần không. Với bạn học AI: giảm tần suất chêm lời tự động, ưu tiên chỉ kích hoạt Ducky/Naveen tại các mốc hay bị hỏi nhất (Ngày 1-4). |

**Kiểm định 3 giả thuyết ở Bước 1:**
- **Giả thuyết 1:** **Đúng một phần (có tương quan mạnh, nhưng xuất hiện ngoại lệ bất ngờ và chưa chứng minh nhân quả).** Nhóm tự viết AI có tỷ lệ xem hết video (64,9% vs 18,2%) và W1 retention (41,7% vs 10,6%) cao gấp 3,6-3,9 lần nhóm không dùng AI. Tuy nhiên, nhóm *chỉ bấm nút* (N = 30) thậm chí cao hơn cả nhóm tự viết (83,3% và 54,2%), cần kết quả gắn nhãn Chặng 3 để loại tin `coc_loc` và kiểm tra lại.
- **Giả thuyết 2:** **Đúng.** Tỷ lệ trả lời bạn học AI chỉ đạt **1,02%** trên tổng lượt hiện (167/16.327, tập trung vào Ducky 3,17% và Naveen 2,28%), nhưng 40 người từng trả lời có tỷ lệ xem hết video đạt **85,0%** (trung bình 10,10 video) và W1 retention **48,7%**, cao rõ rệt so với nhóm có thấy mà không trả lời (49,0% và 29,4%).
- **Giả thuyết 3:** **Đúng.** Tỷ lệ chuyển từ mở tab Sổ sang viết chỉ đạt **21,4%** (24/112, thấp hơn ngưỡng dự đoán 30%), trong khi **66,7%** người viết (16/24) thực sự sửa lại sau nhận xét Snoop (`so_lan_nho_nhan_xet >= 2`), xác nhận nút thắt nằm ở rào cản bắt đầu viết chứ không phải chất lượng vòng lặp nhận xét.
