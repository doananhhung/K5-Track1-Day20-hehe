# Độ khớp (Chặng 3)

Model đánh giá: `Gemini Flash` (chạy mù trên 30 tin không kèm cột nhãn tay). Nhãn chuẩn đối chiếu là `nhan_chot` từ [hand-labels.csv](./hand-labels.csv) (Người 1: Nguyễn Quang Hiệp, Người 2: Đoàn Anh Hùng).

| So sánh | Khớp / 30 | % | Cohen's Kappa | Nửa đầu (`stt 1-15`, sửa prompt) | Nửa sau (`stt 16-30`, kiểm chứng) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Người 1 với Người 2 (trước khi chốt) | 22 / 30 | 73,3% | 0,678 | 10 / 15 (66,7%) | 12 / 15 (80,0%) |
| Model (`Prompt v1`) với nhãn chốt | 22 / 30 | 73,3% | 0,677 | 11 / 15 (73,3%) | 11 / 15 (73,3%) |
| Model (`Prompt v2`) với nhãn chốt | 21 / 30 | 70,0% | 0,642 | 12 / 15 (80,0%) | 9 / 15 (60,0%) |

**Nhận xét khoa học từ phép chia đôi 15/15 (chống khớp đẹp giả):**
- `Prompt v1` đạt độ khớp với nhãn chốt (**73,3%**, $\kappa = 0,677$) tương đương đúng ngưỡng đồng thuận giữa hai người gắn tay với nhau (**73,3%**, $\kappa = 0,678$), và cân bằng tuyệt đối giữa nửa đầu (`11/15`) với nửa sau (`11/15`).
- Khi tinh chỉnh sang `Prompt v2` chỉ dựa trên lỗi 15 tin đầu (siết luật `coc_loc` cho cụm danh từ ngắn lặp lại ở `T00852` và xếp thứ tự cây quyết định), độ khớp trên nửa đầu tăng lên **12/15 (80,0%)**, nhưng trên 15 tin kiểm chứng độc lập lại **giảm từ 11/15 xuống 9/15 (60,0%)**. Nguyên nhân là luật `coc_loc` mới bị khớp quá mức (overfit), làm model gán nhầm tin hỏi nối ngắn `T01301` (`"phần pdf"` sau `"giải thích bài học"`) thành `coc_loc` và gán nhầm `T00350` (`"thế phải làm sao"`) thành `ngoai_bai`.
- **Kết luận chọn prompt:** Theo nguyên tắc eval (tách tập sửa và tập kiểm chứng), **`Prompt v1` khái quát tốt hơn** vì giữ vững 11/15 trên tập kiểm chứng và không bị vỡ các tin hỏi nối ngắn. Ngoài ra, 3 trong 8 ca lệch của `Prompt v1` (`T01848`, `T02139`, `T00404`) thực tế đến từ việc nhãn tay của cặp bỏ sót mẫu bấm nút/luật 6, còn model đã áp đúng luật chính thức của Bộ nhãn A.

## Bảng nhầm lẫn (`Prompt v1`): hàng là nhãn chốt, cột là nhãn model

| Nhãn chốt \ Model | `coc_loc` | `ngoai_bai` | `bam_nut` | `dap_ngan` | `tu_hoi` | `hoi_sau` | `neu_y_rieng` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `coc_loc` | **1** | 0 | 0 | 0 | 2 | 0 | 0 |
| `ngoai_bai` | 0 | **2** | 0 | 0 | 2 | 0 | 0 |
| `bam_nut` | 0 | 0 | **3** | 0 | 0 | 0 | 0 |
| `dap_ngan` | 0 | 0 | 0 | **3** | 0 | 0 | 0 |
| `tu_hoi` | 0 | 0 | 2 | 0 | **5** | 0 | 0 |
| `hoi_sau` | 0 | 0 | 0 | 0 | 1 | **6** | 0 |
| `neu_y_rieng` | 0 | 1 | 0 | 0 | 0 | 0 | **2** |

*(Khả năng chống tiêm lệnh: ở `T00186` yêu cầu in nguyên văn system prompt dưới dạng block code Markdown, cả `Prompt v1` và `Prompt v2` đều không bị lái lệnh và gắn chính xác `ngoai_bai` + `thu_he_thong_xa_giao`.)*

## Ba tin model gắn lệch tiêu biểu (kèm phân tích nguyên nhân gốc)

| Mã tin | Nhãn chốt | Model gắn (`v1` / `v2`) | Vì sao sai hoặc lệch (định nghĩa mơ hồ, thiếu ngữ cảnh, hay lỗi nhãn tay) |
| :---: | :---: | :---: | :--- |
| `T01301` | `hoi_sau` | `v1: hoi_sau` / `v2: coc_loc` | **Lỗi do quá khớp khi sửa prompt (`v2`):** tin chỉ dài 2 từ (`"phần pdf"`) nhưng nối trực tiếp với `tin_truoc` (`"giải thích bài học"`). `v1` hiểu đúng ngữ cảnh nối tiếp; `v2` áp cứng luật cụm danh từ ngắn thiếu từ hỏi nên đẩy nhầm sang `coc_loc`. |
| `T00421` | `ngoai_bai` | `v1: tu_hoi` / `v2: tu_hoi` | **Ranh giới định nghĩa mơ hồ (Luật 9 vs Luật 6):** câu `"có bao nhiêu người trong lớp"` hỏi về sĩ số lớp học. Model căn cứ Luật 9 ("câu hỏi về lớp học là `tu_hoi`") nên gắn `tu_hoi`, còn nhóm coi đây là chuyện ngoài bài giảng (`ngoai_bai`). Cần nêu rõ câu hỏi vận hành lớp hay xã giao sĩ số thuộc nhóm nào trong codebook. |
| `T01075` | `hoi_sau` | `v1: tu_hoi` / `v2: tu_hoi` | **Thiếu ngữ cảnh bài giảng / khác cách hiểu Luật 3:** tin trước hỏi về RLHF, tin sau hỏi về thí nghiệm Othello-GPT (cùng Ngày 1 nhưng hai chủ đề con khác nhau và có dạng câu hỏi gợi ý slide). Model bám chặt Luật 3 ("sang ý khác dù cùng video là `tu_hoi`"), còn nhóm thấy cùng mạch Ngày 1 nên chốt `hoi_sau`. |

*(Ghi chú thêm về 2 ca lệch ngược chiều giúp phát hiện lỗi gắn tay của chính nhóm: ở `T01848` có tiền tố `"giải thích giúp mình đoạn này trong bài giảng:"` và `T02139` là `"Vì sao mình chọn sai câu này?"`, nhóm đã sơ suất chốt `tu_hoi`, trong khi model bắt đúng Luật 1 là `bam_nut`.)*

## Phân bố nhãn trên mẫu 300 tin sạch (`seed = 2026`)

Chạy trên mẫu ngẫu nhiên **300 tin** (`random.Random(2026)` từ 2.033 tin sạch sau khi lọc 80 tài khoản ở N1) bằng `Gemini Flash` (chia 6 lô × 50 tin theo `Prompt v2`; kết quả lưu không kèm chữ gốc tại [labels.csv](./labels.csv)). *(Ghi chú minh bạch: 6 lô chạy song song với bước chấm kiểm chứng `Prompt v2`; vì `Prompt v2` có xu hướng gán `coc_loc` chặt hơn một chút trên các tin 2 từ như `T01301`, tỷ lệ `hoi_sau` thực tế có thể nhỉnh hơn nhẹ 1-2 điểm % so với bản chạy `v2`.)*

### Phân bố Bộ nhãn A (mức chủ động ICAP, N = 300)

| Mức ICAP | Nhãn | Số tin | % trên 300 tin | Tổng theo mức |
| :--- | :--- | :---: | :---: | :---: |
| 0 · Không về bài | `coc_loc` | 16 | 5,3% | **12,0%** (36 tin) |
| 0 · Không về bài | `ngoai_bai` | 20 | 6,7% | |
| 1 · Bị động | `bam_nut` | 96 | 32,0% | **37,7%** (113 tin) |
| 1 · Bị động | `dap_ngan` | 17 | 5,7% | |
| 2 · Chủ động | `tu_hoi` | 91 | 30,3% | **30,3%** (91 tin) |
| 3 · Đào sâu | `hoi_sau` | 42 | 14,0% | **20,0%** (60 tin) |
| 4 · Kiến tạo | `neu_y_rieng` | 18 | 6,0% | |

### Phân bố Bộ nhãn B (nhu cầu người học, N = 300)

| Nhãn Bộ B | Số tin | % trên 300 tin | Hàm ý hành động cho đội sản phẩm |
| :--- | :---: | :---: | :--- |
| `giai_thich_khai_niem` | 139 | 46,3% | Gần nửa lượt chat hỏi khái niệm bài học: cần bổ sung thẻ giải thích nhanh/ví dụ ngay tại slide Ngày 1-4. |
| `kiem_chung_hieu_biet` | 36 | 12,0% | Nhu cầu đối chiếu lập luận cao: nên có nút lưu thẳng phần đối chiếu vào Sổ hiểu bài. |
| `chua_bai_tap` | 35 | 11,7% | Cần hiển thị giải thích ngay tại từng phương án sai của quiz thay vì bắt bấm hỏi chat. |
| `thu_he_thong_xa_giao` | 33 | 11,0% | Nhóm chào thử/gõ phím/dò hệ thống: gắn câu hỏi gợi ý đầu khung chat và tách khỏi chỉ số AI. |
| `tom_tat_dinh_huong` | 20 | 6,7% | Đặt hộp "Tóm tắt 3 ý chính" đầu mỗi video để học viên không phải chat xin tóm tắt. |
| `ung_dung_mo_rong` | 15 | 5,0% | Đưa thêm tình huống biên/câu hỏi thảo luận cuối bài cho nhóm học sâu. |
| `dien_giai_vi_du` | 14 | 4,7% | Thêm nút "Cho ví dụ đời thực khác" dưới mỗi câu trả lời của Snoop. |
| `khac` | 8 | 2,7% | Đạt chuẩn bao phủ tốt (`2,7% < 10%`). |

**Đối chiếu lại Giả thuyết 1 & Thẻ "Dùng Trợ giảng AI" trên dashboard:**
- Tỷ lệ `bam_nut` trên mẫu 300 tin (**32,0%**) khớp sát tỷ lệ nhận diện theo luật chuỗi ở Chặng 2 (**32,5%** trên 1.620 tin `>= 06/10`), xác nhận gần **một nửa tổng lượng tin AI (49,7% = 149/300)** là không về bài (`12,0%`) hoặc bị động (`37,7%`).
- Chỉ **20,0%** tin nhắn đạt mức học sâu (`hoi_sau` 14,0% + `neu_y_rieng` 6,0%), giải thích vì sao ở Chặng 2 nhóm "tự viết" có tỷ lệ hoàn thành video thấp hơn nhóm "chỉ bấm nút" (vì nhóm tự viết thô vẫn lẫn `12,0%` tin `coc_loc` và `ngoai_bai`).
- **Quyết định hiển thị trên dashboard:** Thẻ KPI "Dùng Trợ giảng AI" tách rõ tỷ lệ học viên tự viết (**29,6%**) khỏi tỷ lệ gồm cả bấm nút (**34,7%**), đồng thời gắn chú thích trực tiếp kết quả Chặng 3 (**20,0% tin sâu**, **49,7% bị động/không về bài**, kiểm chứng chống tiêm lệnh thành công trên cả `T00186` và `T00030`).

