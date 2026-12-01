# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên:** Lê Hồng Quân · **MSSV:** 2A202603705 · **Provider / model:** `LLM_PROVIDER=claude-cli`, `MODEL_STRONG=claude-sonnet-5-5`, `MODEL_FAST=claude-haiku-5-5`

## 0. Đọc repo

1. **Công bằng:** mọi hệ thống gọi cùng `llm.chat()` (cùng model, `max_tokens`, `ANSWER_SYSTEM` qua `flat_rag.generate`), chỉ ngữ cảnh khác. Token của thread con (`imap/pmap`) được `_merge` vào `Usage` của thread cha; cache hit vẫn cộng token và latency gốc.
2. **Metadata** mỗi trang: `url, title, section, prev, next, links, symbols`. Chúng dựng lớp deterministic của graph (Part 5), tool `follow_links` (Part 3), so near-duplicate (Part 4) và seed của GraphRAG.
3. **Loại câu hỏi** (25): single_hop 13, multi_hop 4, cross_component 3, aggregation 2, unanswerable 2, conflict 1. Dự đoán trước: flat thua ở aggregation, conflict, cross_component.

## 1. Khám phá corpus

110 trang, 443.612 ký tự; 16 trang gần trùng (Jaccard shingle-5 ≥ 0,5, toàn timeline-react so với timeline-js). Dài nhất `graph-nexus-timeline-js-api` (41.246 ký tự), ngắn nhất `examples-teammessages` (105). Top symbol: `Chart.load` (12 trang), `Chart.layout` (10). 76/110 trang không có symbol. Hệ quả: bản sao chiếm top-k, thông tin chia nhiều trang (q06), và có mâu thuẫn thật giữa các trang (mục 4).

## 2. Chunking, BM25, flat RAG

`heading_chunks`: 808 chunk (median 386 ký tự); `fixed_chunks`: 499 chunk (1200 ký tự). Gold page đủ trong top-6 (23 câu có gold): fixed **92,0%**, heading **93,5%**. Chỉ q11 khác nhau (fixed 2/3 gold, heading 3/3), nên chênh lệch nhỏ, chưa kết luận mạnh. Breadcrumb ("PDF Export > Dependencies") làm đoạn ngắn như "None." vẫn khớp truy vấn; tokenizer tách camelCase (`setMapMode` → `set map mode`).

## 3. Agentic loop

22/25 câu dừng ở bước 1, q13 mất 2 bước (search "Nexus Timeline 2.0 lens replaces closed groups" → sufficient), q24 và q25 mất 4 (search đổi cách diễn đạt về giá license, hết `max_steps`, generator từ chối đúng). Không câu nào dùng `follow_links` nên không có trace thật để dẫn. Chi phí: 2,28 lời gọi/câu (flat 1,0), 2191 token vào (1117), 9,2 s (4,3 s), accuracy không đổi (94% = 94%).

## 4. Compiled wiki

37 dòng CONFLICT, nhiều dòng là mâu thuẫn giả (hai dataset khác nhau). Dòng thật, trích nguyên văn: `CONFLICT: PDF export needs no dependency because the PDF writer is built into Nexus [graph-nexus-features-pdf-export] vs PDF export uses PDFKit ... [graph-nexus-integrations-third-party-libraries]` (thêm một dòng với `about-security`). Đã kiểm trang gốc: `pdf-export` ghi "None." ở Dependencies, hai trang kia ghi dùng PDFKit, nên mâu thuẫn là thật (q11). Index wiki: 132 lời gọi, 209.507 / 76.777 token, ~0,57 USD.

## 5. Knowledge graph

1152 node, 4354 cạnh (deterministic 1242, llm 1008, derived 2104). Node chính: Symbol 266, Feature 223, Option 153, Page 110, Value 104, Library 67. Cạnh chính: MENTIONED_IN 1346, RELATED 758, MENTIONS 434, LINKS_TO 347, REQUIRES 266, CONFIGURED_BY 261.

- **Triple bị loại:** 1008 triple thô, 1008 qua bộ lọc (sai ontology 0%, sai evidence 0%). Bộ lọc quá lỏng (ngưỡng 70% từ trùng), chưa chắc triple đều đúng.
- **3 triple hữu ích:** `3D view -[INCOMPATIBLE_WITH]-> map mode` [features-3d-view]; `EigenCentrality -[IGNORES]-> link direction` [features-graph-centrality]; `centrality metrics -[IGNORES]-> self links` [features-self-links] (đủ cho q06).
- **1 triple sai lọt qua:** `top -[IGNORES]-> top` [layout-basics], evidence "If both are specified, `level` is used." Tự-vòng và sai nghĩa; lọt vì bộ lọc chỉ kiểm quote có trên trang, không kiểm head ≠ tail.

## 6. GraphRAG

- **q11:** seeds `ent:pdf export`, `ent:export`, `ent:nexus` + 3 trang BM25; subgraph 222 node / 494 cạnh, ngữ cảnh có đủ 3 trang gold nhưng generator vẫn chọn một phía (0,5). Flat cũng có đủ 3 gold và cũng 0,5. Chỉ wiki được 1,0 nhờ dòng CONFLICT biên dịch sẵn.
- **Bỏ hub cut-off:** subgraph tăng 222 → 391 node, 494 → 1091 cạnh, nhưng sau xếp hạng (MAX_FACTS 40, MAX_PAGES 6) ngữ cảnh q11 giữ nguyên (2635 token), nên accuracy không đổi. Hub cut-off tiết kiệm công duyệt; lọc nhiễu nhờ bước xếp hạng.

## 7. Benchmark

| system | accuracy | gold recall | latency (s) | LLM calls | tokens in / out | cost/q (USD) |
|---|---|---|---|---|---|---|
| closed_book | 10% | 0% | 6.39 | 1.0 | 47 / 228 | 0.0024 |
| flat | 94% | 93% | 4.27 | 1.0 | 1117 / 121 | 0.0034 |
| agentic | 94% | 92% | 9.18 | 2.3 | 2191 / 173 | 0.0032 |
| wiki | 84% | 96% | 4.20 | 1.0 | 2135 / 113 | 0.0054 |
| graph | 94% | 98% | 6.92 | 1.0 | 2620 / 134 | 0.0066 |
| hybrid | 96% | 98% | 6.79 | 1.0 | 2842 / 135 | 0.0070 |

Bảng theo loại câu và điểm từng câu: `out/benchmark.md`.

1. **Theo loại:** single_hop: flat/agentic 100%, graph 96% (q03), wiki 81% (q20 mất `GraphNexus.info()`). conflict (q11): chỉ wiki 100%, còn lại 50%. multi_hop: wiki 100%, còn lại 88% (q18). cross_component: flat/agentic 100%, graph/hybrid/wiki 67% (graph hụt q14, wiki hụt q09). aggregation: tất cả 75% (q07 0,5 ở mọi hệ thống). unanswerable: 100% trừ closed_book 75%.
2. **Recall vs accuracy:** recall không giải thích accuracy. Wiki recall 96% nhưng accuracy thấp nhất (84%): q20, q09 recall 1,0 mà 0 điểm vì tóm tắt đánh mất chi tiết. q07 của flat recall 1,0 nhưng 0,5; graph q14 recall 0,5 và sai.
3. **Hoà vốn:** index wiki 0,566 USD, graph 0,782 USD; mỗi câu wiki +0,0020, graph +0,0032 USD so với flat (ngữ cảnh dài ~2×). Tiết kiệm mỗi câu âm nên **không bao giờ hoà vốn** trên corpus này.
4. **Kiểm tay 5 câu** (do tôi đọc câu trả lời so với đáp án trong `questions.json`): flat q07 (0,5), flat q11 (0,5), wiki q11 (1,0), wiki q20 (0), graph q14 (0): đồng ý với judge **5/5** (trang q20, q14 thật sự có đáp án trong docs). Judge cùng model với generator nên có thể ưu ái văn phong của chính nó; mẫu 5 câu nhỏ nên 5/5 chưa chứng minh judge không lệch.

Bootstrap 95% (1000 lần, seed 0) chênh lệch accuracy: flat − graph = +0,06 [0,00; 0,16]; flat − wiki = +0,10 [−0,04; 0,26]; flat − agentic = 0; flat − closed_book = +0,84 [0,72; 0,94]. Chỉ closed_book kém rõ rệt. Nhóm multi_hop + cross_component + conflict (n=8): flat/agentic/wiki 87,5%, graph/hybrid 75%: **không đạt** bonus graph (cần hơn flat ≥ 15 điểm).

## 7b. Bonus — Global summaries

`kb/global_rag.py`: Louvain (seed 0, resolution 3,0) trên đồ thị trang (RELATED + LINKS_TO) cho **20 cộng đồng**, mỗi cộng đồng một bản tóm tắt có trích slug. Hai biến thể chạy đủ 25 câu: `global` (cả 20 tóm tắt trong một prompt) và `global_mr` (map-reduce như arXiv:2404.16130). Index: 20 lời gọi, 37.916 / 17.805 token, ~0,254 USD.

| hệ thống | aggregation (n=2) | 25 câu | gold recall | cost/q (USD) | latency (s) |
|---|---|---|---|---|---|
| flat | 75% | 94% | 93% | 0,0034 | 4,3 |
| global | 75% | 84% | 100% | 0,0375 | 7,1 |
| global_mr | 75% | 86% | 91% | 0,0054 | 463,8 (21 lời gọi) |

- **Aggregation:** q21 cả hai 1,0 (như flat); q07 chỉ 0,5 ở mọi hệ thống. Global **ngang** flat, không hơn; n=2 quá nhỏ để kết luận.
- **Giúp:** conflict q11 đạt 1,0 (flat 0,5) vì tóm tắt đặt hai trang mâu thuẫn cạnh nhau; multi_hop của global_mr 100% (flat 88%).
- **Hại:** single_hop 100% → 81% (q08, q12, q16, q19, q22) do tóm tắt rơi chi tiết; `global` đắt ~11× flat, `global_mr` chậm ~100×.
- **Kết luận:** dùng cho câu tổng quan toàn corpus hoặc tìm mâu thuẫn, không làm mặc định cho tra cứu điểm.

## 8. Khuyến nghị

*"Với một bộ tài liệu SDK thật của công ty, tôi sẽ chọn flat RAG với chunk theo heading + breadcrumb (BM25, có thể thêm embedding) làm mặc định vì nó đạt 94% accuracy, 93% recall với chi phí thấp nhất (0,0034 USD/câu, 1 lời gọi) và không tốn chi phí index; agentic không thêm accuracy mà tốn gấp ~2 lần lời gọi và latency."* Wiki chỉ đáng thêm nếu cần phát hiện mâu thuẫn (q11) và chấp nhận mất chi tiết (q09, q20); graph chưa chứng minh được giá trị trên 25 câu này. Độ tin cậy thấp vì cỡ mẫu nhỏ, một lần chạy.
