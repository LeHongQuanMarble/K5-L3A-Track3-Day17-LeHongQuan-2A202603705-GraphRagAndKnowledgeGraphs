# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên:** Lê Hồng Quân · **MSSV:** 2A202603705 · **Provider / model:** `LLM_PROVIDER=claude-cli`, `MODEL_STRONG=claude-sonnet-5-5`, `MODEL_FAST=claude-haiku-5-5`

## 0. Đọc repo

1. **Công bằng:** mọi hệ thống gọi cùng `llm.chat()` (cùng model, cùng `max_tokens`, cùng `ANSWER_SYSTEM` qua `flat_rag.generate`), chỉ ngữ cảnh khác. Token của thread con (`imap/pmap`) được `_merge` vào bộ đếm `Usage` của thread cha khi mỗi worker xong; cache hit vẫn cộng token và latency gốc nên chạy lại cho số liệu như lần đầu.
2. **Metadata** mỗi trang: `url, title, section, prev, next, links, symbols`. `section/links/next/symbols` dùng để dựng lớp deterministic của graph (Part 5); `links` còn là tool `follow_links` của agentic (Part 3); `section` dùng để so near-duplicate khác section (Part 4); `symbols` cho MENTIONS/MEMBER_OF và seed của GraphRAG.
3. **Loại câu hỏi** (25 câu): single_hop 13, multi_hop 4, cross_component 3, aggregation 2, unanswerable 2, conflict 1. Dự đoán trước khi chạy: flat thua ở aggregation, conflict, cross_component.

## 1. Khám phá corpus

110 trang, 443.612 ký tự. Số trang theo section: timeline-js 24, timeline-react 21, examples 13, features 12, installing 10, basics 8, best-practices 7, integrations 6, about 5, graph-nexus 3, site 1.

Dài nhất: `graph-nexus-timeline-js-api` (41.246 ký tự), ngắn nhất: `examples-teammessages` (105). **16 trang gần trùng** (Jaccard shingle-5 ≥ 0,5, toàn bộ là timeline-react so với timeline-js). Top symbol: `Chart.load` (12 trang), `Chart.layout` (10), `Chart.foreground` (8), `Chart.expand/merge/options/setProperties` (6). 76/110 trang không có symbol nào.

Nhận xét: 16 trang trùng làm top-k bị chiếm bởi bản sao cùng nội dung; thông tin chia nhiều trang (PDF ở 4 trang, q06 cần self-links + centrality); và có mâu thuẫn thật giữa các trang (mục 4), nên chunk-level retrieval dễ lấy một phía.

## 2. Chunking, BM25, flat RAG

`heading_chunks`: 808 chunk (median 386 ký tự) so với `fixed_chunks`: 499 chunk (1200 ký tự). Gold page có đủ trong top-6 (23 câu có gold): fixed **92,0%**, heading **93,5%** recall trung bình.

| Câu hỏi | Gold page | fixed top-6 đủ gold? | heading top-6 đủ gold? |
|---|---|---|---|
| q01 | integrations-webgl | có | có |
| q03 | basics-layout-basics | có | có |
| q06 | self-links + graph-centrality | có | có |
| q19 | installing-upgrading | có | có |
| q11 | pdf-export + about-security + third-party-libraries | **không** (2/3) | **có** |

Chỉ q11 khác nhau trong 23 câu, nên chênh lệch nhỏ và chưa đủ để kết luận mạnh. Breadcrumb ("PDF Export > Dependencies") đưa tên trang và tiêu đề section vào văn bản được lập chỉ mục, nên một đoạn ngắn như "None." vẫn khớp truy vấn "PDF export dependency". Tokenizer tách camelCase/dotted name (`setMapMode` → `set map mode`) để từ trong câu hỏi tự nhiên khớp được với tên API.

## 3. Agentic loop

Phân bố số bước (số verdict của judge) trên 25 câu: 22 câu dừng ở bước 1, q13 mất 2, q24 và q25 mất 4 (hết bước).

| Câu | Số bước | Chuỗi hành động | Dừng vì |
|---|---|---|---|
| q01 (dừng ngay) | 1 | judge: sufficient → answer | đủ ngữ cảnh |
| q13 | 2 | search("Nexus Timeline 2.0 lens replaces closed groups") → judge sufficient | đủ sau 1 search |
| q24 (unanswerable) | 4 | 4 lần search đổi cách diễn đạt về giá license | hết `max_steps` / action cuối không thêm bằng chứng → generator từ chối |

Không câu nào trong 25 câu dùng `follow_links`: judge luôn chọn `search`. Vì vậy tôi không có trace `follow_links` thật để dẫn. Chi phí: agentic trung bình **2,28 lời gọi LLM/câu** so với 1,0 của flat, token vào 2191 so với 1117, latency 9,2 s so với 4,3 s; kết quả accuracy không đổi (94% = 94%). (Token là ước lượng ~4 ký tự/token do provider `claude-cli`.)

## 4. Compiled wiki

- Wiki có **37 dòng CONFLICT** (nhiều dòng là "mâu thuẫn" giả, vd. hai dataset khác nhau). Dòng đúng mâu thuẫn PDF, trích nguyên văn: `CONFLICT: PDF export needs no dependency because the PDF writer is built into Nexus [graph-nexus-features-pdf-export] vs PDF export uses PDFKit and can also use SVG-to-PDFKit [graph-nexus-integrations-third-party-libraries]` và một dòng nữa với `[graph-nexus-about-security]`. Kiểm tra trang gốc: `pdf-export` nói "None." ở mục Dependencies còn `third-party-libraries` và `about-security` nói dùng PDFKit, nên mâu thuẫn là thật (khớp mô tả q11).
- Chi phí index wiki: 132 lời gọi (110 fast + 22 strong), 209.507 token vào / 76.777 token ra, ~0,57 USD (theo giá trong `.env`, token ước lượng).

## 5. Knowledge graph

Tổng: 1152 node, 4354 cạnh.

| Loại node | Số lượng | Quan hệ (cạnh) | Số lượng | Lớp |
|---|---|---|---|---|
| Symbol | 266 | MENTIONS | 434 | deterministic |
| Page | 110 | LINKS_TO | 347 | deterministic |
| Feature | 223 | MEMBER_OF | 256 | deterministic |
| Option | 153 | IN_SECTION / NEXT | 110 / 95 | deterministic |
| Value | 104 | REQUIRES / CONFIGURED_BY | 266 / 261 | llm |
| Library | 67 | PART_OF / DEFAULT_IS | 168 / 97 | llm |
| Component / Method | 66 / 66 | ALTERNATIVE_TO / INCOMPATIBLE_WITH | 85 / 51 | llm |
| Mode / Event | 44 / 31 | IGNORES / REPLACED_BY | 50 / 30 | llm |
| Section / Object | 11 / 11 | MENTIONED_IN / RELATED | 1346 / 758 | derived |

Theo lớp: deterministic 1242 cạnh, llm 1008, derived 2104 (1242 + 1008 + 2104 = 4354).

- **Tỉ lệ triple bị loại:** từ phản hồi LLM đã cache, 1008 triple thô và cả 1008 qua bộ lọc: sai ontology 0%, sai evidence 0%. Tức bộ lọc không loại gì, vì Sonnet đã tuân thủ ontology và trích dẫn nguyên văn, và ngưỡng evidence (70% từ trùng) khá dễ qua; con số 0% này cho thấy bộ lọc quá lỏng chứ chưa chắc triple đều đúng.
- **3 triple hữu ích nhất:** `3D view -[INCOMPATIBLE_WITH]-> map mode` [features-3d-view] ("view3d is ignored while a map is shown"); `EigenCentrality -[IGNORES]-> link direction` [features-graph-centrality]; `centrality metrics -[IGNORES]-> self links` [features-self-links] (đủ cho q06).
- **1 triple sai lọt qua:** `top -[IGNORES]-> top` [graph-nexus-basics-layout-basics], evidence "If both are specified, `level` is used." Đây là tự-vòng (head = tail) và quan hệ không đúng nghĩa; lọt vì bộ lọc chỉ kiểm quote có trên trang, không kiểm head ≠ tail hay quan hệ có thật sự được quote ủng hộ. Một ví dụ khác: `combo().open INCOMPATIBLE_WITH map mode | combo().open() | combo().close()` có head bị gộp chuỗi.

## 6. GraphRAG

- **q11** ("Does PDF export in Nexus require any third-party library?"): seeds là `ent:pdf export`, `ent:export`, `ent:nexus` cộng 3 trang BM25. Subgraph 222 node / 494 cạnh; ngữ cảnh gồm đủ 3 trang gold (`pdf-export`, `about-security`, `third-party-libraries`), nhưng generator vẫn chọn một phía (điểm 0,5). Top-6 của flat: third-party-libraries, about-security, basics-architecture, graph-nexus, chart-export, pdf-export (cũng có đủ 3 gold, cũng 0,5). Chỉ wiki được 1,0 vì đã biên dịch sẵn dòng CONFLICT.
- **Bỏ hub cut-off:** subgraph tăng từ 222 lên 391 node và từ 494 lên 1091 cạnh, nhưng sau bước xếp hạng (MAX_FACTS = 40, MAX_PAGES = 6) ngữ cảnh cuối cùng của q11 giống hệt (cùng 2635 token, cùng trang), nên chất lượng câu trả lời không đổi trong trường hợp này. Hub cut-off chủ yếu giúp tiết kiệm công duyệt đồ thị, còn lọc nhiễu thì nhờ bước xếp hạng. (`pages` của graph gồm cả trang được trích trong facts nên recall của graph hơi rộng tay hơn flat.)

## 7. Benchmark

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 10% | 0% | 6.39 | 1.0 | 47 / 228 | 0.0024 | 0 |
| flat | 94% | 93% | 4.27 | 1.0 | 1117 / 121 | 0.0034 | 0 |
| agentic | 94% | 92% | 9.18 | 2.3 | 2191 / 173 | 0.0032 | 0 |
| wiki | 84% | 96% | 4.20 | 1.0 | 2135 / 113 | 0.0054 | 0 |
| graph | 94% | 98% | 6.92 | 1.0 | 2620 / 134 | 0.0066 | 0 |
| hybrid | 96% | 98% | 6.79 | 1.0 | 2842 / 135 | 0.0070 | 0 |

(Bảng theo loại câu và điểm từng câu: xem `out/benchmark.md`.)

1. **Thắng theo loại:** single_hop (n=13): flat/agentic 100%, graph/hybrid 96% (q03: graph trả lời "organic" nhưng nói docs không mô tả loại layout), wiki 81% (q20: wiki mất `GraphNexus.info()` nên trả "không có"). conflict (n=1, q11): chỉ wiki 100%, còn lại 50% vì chọn một phía. multi_hop (n=4): wiki 100%, còn lại 88% (q18 thiếu "major release khoảng một năm"). cross_component (n=3): flat/agentic 100%, graph/hybrid/wiki 67% (graph hụt q14, wiki hụt q09). aggregation (n=2): tất cả 75% (q07 chỉ 0,5 ở mọi hệ thống). Unanswerable: flat/agentic/wiki/graph/hybrid đều 100%, closed_book 75%.
2. **Recall và accuracy:** recall không giải thích được accuracy: wiki có recall 96% nhưng accuracy thấp nhất trong các hệ thống có retrieval (84%). q20 và q09 của wiki có recall 1,0 mà sai (0 điểm), vì wiki tóm tắt thành facts và đánh mất chi tiết cần (`GraphNexus.info()`; combo bị đóng khi sang map mode) dù vẫn trích đúng trang. q07 của flat cũng recall 1,0 nhưng chỉ 0,5. Ngược lại graph q14 recall 0,5 và sai.
3. **Điểm hoà vốn:** chi phí index: wiki 0,566 USD, graph 0,782 USD. Chi phí mỗi câu: flat 0,0034, wiki 0,0054, graph 0,0066. Wiki và graph đắt hơn flat ở mỗi câu hỏi (+0,0020 và +0,0032 USD vì ngữ cảnh dài hơn ~2×), nên **không bao giờ hoà vốn** so với flat trên corpus này: tiết kiệm mỗi câu âm, đồng nghĩa chi phí index chưa bao giờ được bù. 
4. **Kiểm tra tay 5 câu** (do tôi đọc câu trả lời so với đáp án tham chiếu trong `questions.json`): flat q07 (0,5), flat q11 (0,5), wiki q11 (1,0), wiki q20 (0), graph q14 (0): đồng ý với judge **5/5** (trang q20 và q14 thật sự có đáp án trong docs, nên điểm 0 là đúng). Thiên lệch có thể có khi judge cùng model với generator: judge ưu ái văn phong của chính model (Panickssery et al.), thiên vị câu dài; mẫu 5 câu quá nhỏ nên 5/5 chưa chứng minh judge không lệch.

Bootstrap 95% (1000 lần, seed 0) cho chênh lệch accuracy: flat − graph = +0,06 [0,00; 0,16]; flat − wiki = +0,10 [−0,04; 0,26]; flat − agentic = 0 [0; 0]; graph − hybrid = 0 [0; 0]; flat − closed_book = +0,84 [0,72; 0,94]. Chỉ closed_book kém rõ rệt. flat so với graph/wiki: khoảng chứa (hoặc chạm) 0, chưa đủ bằng chứng để nói hơn kém. Nhóm multi_hop + cross_component + conflict (n=8): flat/agentic/wiki 87,5%, graph/hybrid 75%: **không đạt** điều kiện bonus (graph không hơn flat ≥ 15 điểm).

## 7b. Bonus — Global summaries

Cài đặt trong `kb/global_rag.py`: Louvain (`networkx.community.louvain_communities`, seed 0, resolution 3,0) trên đồ thị trang (cạnh RELATED + LINKS_TO) cho **20 cộng đồng**; mỗi cộng đồng được tóm tắt một lần từ `page_notes.json` (có trích slug trang). Hai biến thể, cả hai chạy đủ 25 câu trong `out/benchmark.md`: `global` (đưa toàn bộ 20 tóm tắt vào một prompt) và `global_mr` (map-reduce như Edge et al. 2024, arXiv:2404.16130: mỗi cộng đồng trích câu liên quan rồi gộp). Chi phí index: 20 lời gọi, 37.916 / 17.805 token, ~0,254 USD.

| hệ thống | aggregation (n=2) | toàn bộ 25 câu | gold recall | cost/câu (USD) | latency (s) |
|---|---|---|---|---|---|
| flat | 75% | 94% | 93% | 0,0034 | 4,3 |
| global | 75% | 84% | 100% | 0,0375 | 7,1 |
| global_mr | 75% | 86% | 91% | 0,0054 | 463,8 (21 lời gọi) |

- **Aggregation:** q21 cả hai biến thể 1,0 (như flat); q07 chỉ 0,5 ở mọi hệ thống, global cũng vậy. Vậy trên 2 câu aggregation, global **ngang** flat chứ không hơn: cỡ mẫu n=2 quá nhỏ để kết luận nào về lợi thế của global search.
- **Chỗ global giúp:** conflict q11 đạt 1,0 (flat 0,5): tóm tắt cộng đồng đặt hai trang mâu thuẫn (pdf-export vs third-party-libraries) cạnh nhau; multi_hop của global_mr 100% (flat 88%, q18).
- **Chỗ global hại:** single_hop giảm 100% → 81% (q08, q12, q16, q19, q22 mất 0,5) vì tóm tắt làm rơi chi tiết/giá trị chính xác. Chi phí `global` gấp ~11× flat (18.103 token vào/câu); `global_mr` rẻ hơn nhưng chậm gấp ~100× (21 lời gọi tuần tự theo cộng đồng).
- **Kết luận:** global summaries đáng dùng cho câu hỏi tổng quan toàn corpus hoặc phát hiện mâu thuẫn, không dùng làm mặc định cho tra cứu điểm. Giới hạn: 2 câu aggregation, một lần chạy, judge cùng model.

## 8. Khuyến nghị

*"Với một bộ tài liệu SDK thật của công ty, tôi sẽ chọn flat RAG với chunk theo heading + breadcrumb (BM25, có thể thêm embedding) làm mặc định vì nó đạt 94% accuracy, 93% recall với chi phí thấp nhất (0,0034 USD/câu, 1 lời gọi) và không tốn chi phí index; agentic không thêm accuracy mà tốn gấp ~2 lần lời gọi và latency."* Wiki biên dịch chỉ đáng thêm nếu cần phát hiện mâu thuẫn giữa các trang (q11: duy nhất đạt 100%) và phải chấp nhận mất chi tiết (q09, q20); graph chưa chứng minh được giá trị trên 25 câu này. Kết luận có độ tin cậy thấp vì cỡ mẫu nhỏ.
