# Đặc tả Kiến trúc Đội ngũ AI Agent (Leader–Worker, Worktree Isolation & Self-Upgrade)

> **Tài liệu này dành cho AI Agent tiếp nhận dự án.** Đọc toàn bộ đặc tả này trước khi thiết kế hoặc viết code.

---

## 1. Mục tiêu & 4 Yêu cầu Bắt buộc

Xây dựng một hệ thống điều phối đội ngũ AI Agent hoạt động như một phòng kỹ thuật thực thụ, đáp ứng đầy đủ 4 yêu cầu sau:

1. **Leader (Trưởng phòng) điều phối toàn diện:**
   - Nhận yêu cầu từ người dùng, chủ động hỏi lại các thông tin còn thiếu/mơ hồ trước khi làm.
   - Lập kế hoạch (`Plan`), tách thành các task độc lập về phạm vi file, và phân công cho các Worker.
   - Trả lời câu hỏi của Worker khi Worker vướng thông tin (tự giải đáp từ plan/codebase, chỉ đẩy lên người dùng nếu liên quan đến quyết định nghiệp vụ).
   - Khi Worker báo hoàn thành: chạy rà soát/kiểm tra lỗi, yêu cầu sửa lại (`REWORK`) nếu chưa đạt, hoặc merge kết quả rồi giao task tiếp theo.
2. **Worker (Nhân viên) thực thi có kỷ luật:**
   - Nhận việc từ Leader (`ASSIGN`), làm việc trong không gian riêng.
   - Nếu thiếu thông tin hoặc gặp bất định: tạm dừng (`BLOCKED`) và gửi câu hỏi (`QUESTION`) về Leader, chờ nhận `ANSWER` mới chạy tiếp.
   - Làm xong: gửi báo cáo (`REPORT`) kèm kết quả kiểm thử về Leader và chuyển về trạng thái chờ (`IDLE`) để nhận việc kế tiếp.
3. **Cô lập thư mục làm việc tuyệt đối:**
   - Mỗi Worker làm việc trong một thư mục và nhánh Git riêng biệt (Git Worktree).
   - Tuyệt đối không sửa đè file của nhau; chỉ Leader (sau khi qua cổng kiểm định) mới được merge vào nhánh chính.
4. **Đội ngũ tự nâng cấp an toàn trong quá trình làm việc:**
   - Tự ghi nhận lỗi và bài học kinh nghiệm sau mỗi task.
   - Tự đề xuất cải tiến prompt/skill/rule và **bắt buộc kiểm định bằng bộ Eval** trước khi áp dụng chính thức (không tự sửa làm giảm chất lượng).

---

## 2. Repo Tham khảo Cốt lõi (theo từng bài toán)

| Bài toán | Repo | Link nguồn trực tiếp | Điểm cần tham khảo & học hỏi |
| --- | --- | --- | --- |
| **Leader ↔ Worker & Mailbox 2 chiều** | `gastownhall/gastown` | https://github.com/gastownhall/gastown | Mô hình Mayor (Leader) + Workers, hộp thư 2 chiều (mailbox), trạng thái chờ việc, Reviewer/Refinery merge tuần tự. |
| **Tổ chức theo vai trò & Ngân sách** | `paperclipai/paperclip` | https://github.com/paperclipai/paperclip | Sơ đồ cấp bậc phòng ban, hàng đợi task, luồng phê duyệt đầu ra, kiểm soát chi phí/token từng agent. |
| **Kỷ luật Hỏi → Plan → Review** | `obra/superpowers` | https://github.com/obra/superpowers | Quy trình Markdown/skill: bắt buộc làm rõ yêu cầu → viết plan → giao subagent → review 2 lớp (đúng spec + chất lượng code). |
| **State Machine & Human-in-the-loop** | `langchain-ai/langgraph` | https://github.com/langchain-ai/langgraph | Cơ chế tạm dừng (`interrupt`) chờ trả lời, lưu checkpoint phục hồi khi crash, vòng lặp đồ thị Leader ↔ Worker ↔ Reviewer. |
| **Cô lập Git Worktree** | `BloopAI/vibe-kanban` | https://github.com/BloopAI/vibe-kanban | Quản lý task song song gắn với từng Git Worktree và branch riêng biệt. |
| **Điều phối Fleet Agent đến khi Merge** | `OrchestratorInc/agent-orchestrator` | https://github.com/OrchestratorInc/agent-orchestrator | Vòng đời chạy, giám sát nhiều coding agent từ task đến PR/merge. |
| **Cô lập Sandbox mạnh (nếu cần)** | `bytedance/deer-flow` | https://github.com/bytedance/deer-flow | Sandbox riêng cho từng subagent (tách môi trường chạy, terminal, tool) + message gateway. |
| **Tự nâng cấp có kiểm chứng (Eval Gate)** | `google-research/harness2` | https://github.com/google-research/harness2 | Vòng lặp `Propose -> Probe -> Compose`: chỉ chấp nhận bản nâng cấp prompt/tool/harness khi chạy test tốt hơn bản cũ. |
| **Tự rút kinh nghiệm thành Skill** | `NousResearch/hermes-agent` | https://github.com/NousResearch/hermes-agent | Tự tổng hợp bài học sau mỗi task thành skill & memory dùng cho phiên sau. |
| **Instincts & Rule dùng chung** | `affaan-m/ECC` | https://github.com/affaan-m/ECC | Phát hiện mẫu lỗi lặp lại và đúc kết thành quy tắc chung cho toàn đội. |
| **Bộ nhớ dài hạn đa Agent** | `letta-ai/letta`, `ruvnet/ruflo` | https://github.com/letta-ai/letta , https://github.com/ruvnet/ruflo | Kiến trúc stateful memory tự cập nhật và chia sẻ tri thức giữa nhiều agent. |

### 2.1. Repo tham khảo mở rộng (đã rà soát trong phiên)

- **Hệ sinh thái Coding Agent / Antigravity / CLI:**
  - `wshobson/agents`: https://github.com/wshobson/agents — bộ agent/skill/plugin chuẩn Markdown dùng cho Antigravity CLI, Claude Code, Codex CLI, Cursor, OpenCode.
  - `sandbox-quantum/switch`: https://github.com/sandbox-quantum/switch — nối nhiều coding agent (kể cả Antigravity/Gemini) vào Slack, Discord, Telegram, Teams qua MCP.
  - `spacering-net/codeg`: https://github.com/spacering-net/codeg — workspace gom nhiều phiên coding agent chạy song song.
  - `Yeachan-Heo/oh-my-claudecode`: https://github.com/Yeachan-Heo/oh-my-claudecode — bộ điều phối team cho Claude Code.
  - `Yeachan-Heo/oh-my-codex`: https://github.com/Yeachan-Heo/oh-my-codex — bộ điều phối team & hook cho Codex CLI.
  - `tienthanh1993/antigravity-swarm-controls`: https://github.com/tienthanh1993/antigravity-swarm-controls — chỉ tham khảo UI/adapter chọn model & effort; lưu ý có cơ chế patch `app.asar`/binary nên không dùng cách patch này cho hệ thống mới.
- **Framework Multi-Agent (Python / TypeScript / Visual):**
  - `crewAIInc/crewAI`: https://github.com/crewAIInc/crewAI — tạo đội agent theo vai trò (Manager, Coder, Reviewer) nhanh gọn.
  - `google/adk-python`: https://github.com/google/adk-python — Agent Development Kit chính chủ Google (code-first, có eval).
  - `google/ax`: https://github.com/google/ax — runtime điều phối agentic orchestration của Google.
  - `openai/openai-agents-python`: https://github.com/openai/openai-agents-python — framework gọn nhẹ với cơ chế handoffs và guardrails.
  - `microsoft/autogen`: https://github.com/microsoft/autogen & `ag2ai/ag2`: https://github.com/ag2ai/ag2 — mô hình nhiều agent trao đổi/phản biện hội thoại.
  - `rowboatlabs/rowboat`: https://github.com/rowboatlabs/rowboat — xây dựng đội ngũ agent làm việc trong group chat.

---

## 3. Kiến trúc Tổng thể & Luồng Tương tác

### 3.1. Sơ đồ kiến trúc tổng thể

```mermaid
flowchart TD
    U["Người dùng"] <-->|"Giao việc / Trả lời làm rõ / Duyệt"| L["Leader - Trưởng phòng"]
    L -->|"1. Lập Plan và chia Task"| B["Task Board và Mailbox - SQLite"]
    L <-->|"2. Giao việc / Trả lời câu hỏi / Review"| B

    B <-->|"Nhận việc / Hỏi lại / Báo cáo"| W1["Worker 1 - Worktree wt-1 / branch agent-T01"]
    B <-->|"Nhận việc / Hỏi lại / Báo cáo"| W2["Worker 2 - Worktree wt-2 / branch agent-T02"]

    W1 -->|"Submit diff"| G["Verification Gate - Test, Lint, Check phạm vi file"]
    W2 -->|"Submit diff"| G
    G -->|"Fail -> trả về REWORK"| B
    G -->|"Pass -> Leader review và merge"| M["Repo chính - main"]

    G -.->|"Log lỗi và trace"| E["Self-Upgrade Loop - Propose, Probe, Compose"]
    M -.->|"Cập nhật rules/skills đã kiểm chứng"| K["Tri thức chung - prompts, skills, lessons"]
    K -.->|"Nạp cho phiên sau"| L
    K -.->|"Nạp cho phiên sau"| W1
    K -.->|"Nạp cho phiên sau"| W2
```

### 3.2. Luồng hỏi-đáp 2 chiều & vòng đời Nhân viên

```mermaid
sequenceDiagram
    participant U as Nguoi dung
    participant L as Leader
    participant W as Worker (Worktree rieng)

    U->>L: Giao muc tieu lon
    L->>U: Hoi cac diem con mo ho (gom 1 lan)
    U->>L: Xac nhan yeu cau va duyet Plan
    L->>W: ASSIGN (task_id, goal, allowed_paths, done_criteria)
    Note over W: Trang thai WORKING
    W->>L: QUESTION (thieu thong tin hoac vuong thiet ke)
    Note over W: Trang thai BLOCKED (cho tra loi)
    alt Leader tu biet tu Plan hoac Codebase
        L->>W: ANSWER (giai dap ngay)
    else Can quyet dinh tu nguoi dung
        L->>U: Hoi nguoi dung
        U->>L: Tra loi
        L->>W: ANSWER
    end
    W->>L: REPORT (summary, branch, test_output)
    Note over W: Trang thai IDLE (doi viec tiep)
    L->>L: Review diff va chay Verification Gate
    alt Co loi hoac chua dat tieu chi
        L->>W: REWORK (danh sach loi cu the)
    else Dat chuan
        L->>L: Merge vao main va don worktree
        L->>W: ASSIGN (task tiep theo trong hang doi)
    end
```

**Nguyên tắc giao tiếp chống nhiễu:**
- Worker **chỉ trao đổi qua Mailbox với Leader**, không hỏi trực tiếp người dùng.
- Leader lọc toàn bộ câu hỏi kỹ thuật (đọc codebase, plan, docs để tự trả lời); chỉ hỏi người dùng khi gặp quyết định nghiệp vụ, ưu tiên sản phẩm hoặc thay đổi phạm vi.

---

## 4. Hợp đồng Dữ liệu & Vòng đời

### 4.1. Vòng đời trạng thái Worker
- `IDLE`: Sẵn sàng nhận task mới từ hàng đợi.
- `WORKING`: Đang thực thi task trong worktree riêng.
- `BLOCKED`: Đã gửi `QUESTION` lên Leader, tạm dừng chờ `ANSWER`.
- `SUBMITTED`: Đã gửi `REPORT`, đang chờ Verification Gate + Leader review.
- `REWORK`: Bị trả về kèm danh sách lỗi cần khắc phục trên cùng branch/worktree.

### 4.2. Định dạng Message chuẩn trong Mailbox (6 loại duy nhất)

```json
{
  "id": "msg_042",
  "type": "ASSIGN | QUESTION | ANSWER | REPORT | REWORK | APPROVE",
  "from": "worker-1",
  "to": "leader",
  "task_id": "T03",
  "created_at": "2026-12-15T12:00:00Z",
  "payload": {
    "summary": "API login cần hỗ trợ refresh token không?",
    "options": ["Có (khuyến nghị)", "Không, chỉ access token"],
    "blocking": true
  }
}
```

Quy ước `payload` tối thiểu theo từng `type`:
- `ASSIGN`: `{ goal, allowed_paths[], done_criteria[], context_lessons[], branch, worktree_path }`
- `QUESTION`: `{ summary, details, options[]?, blocking }`
- `ANSWER`: `{ reply_to_msg_id, decision, rationale }`
- `REPORT`: `{ summary, branch, changed_files[], commands_run[], test_result }`
- `REWORK`: `{ defects[], required_checks[], hints }`
- `APPROVE`: `{ merge_commit, notes }`

### 4.3. Lược đồ SQLite tối giản (`board.db`)

```sql
CREATE TABLE workers (
  id TEXT PRIMARY KEY,
  role TEXT NOT NULL,
  status TEXT NOT NULL,          -- IDLE | WORKING | BLOCKED | SUBMITTED | REWORK
  current_task_id TEXT,
  worktree_path TEXT,
  updated_at TEXT NOT NULL
);

CREATE TABLE tasks (
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL,
  goal TEXT NOT NULL,
  allowed_paths TEXT NOT NULL,   -- JSON array glob patterns
  done_criteria TEXT NOT NULL,   -- JSON array
  depends_on TEXT NOT NULL,      -- JSON array task IDs
  assigned_to TEXT,
  branch TEXT,
  status TEXT NOT NULL,          -- PENDING | IN_PROGRESS | BLOCKED | IN_REVIEW | REWORK | DONE | FAILED
  rework_count INTEGER DEFAULT 0,
  updated_at TEXT NOT NULL
);

CREATE TABLE messages (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL,            -- ASSIGN | QUESTION | ANSWER | REPORT | REWORK | APPROVE
  sender TEXT NOT NULL,
  recipient TEXT NOT NULL,
  task_id TEXT NOT NULL,
  payload TEXT NOT NULL,         -- JSON
  read_at TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE runs (
  id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL,
  worker_id TEXT NOT NULL,
  started_at TEXT NOT NULL,
  finished_at TEXT,
  exit_status TEXT,
  token_usage INTEGER DEFAULT 0,
  summary TEXT
);
```

---

## 5. Quy tắc Cô lập Thư mục & Merge An toàn

1. **Khởi tạo Worktree riêng khi phát việc:**
   ```bash
   git worktree add ../worktrees/T01 -b agent/T01 main
   git worktree add ../worktrees/T02 -b agent/T02 main
   ```
2. **Phân tách phạm vi file (`allowed_paths`):**
   - Khi lập Plan, Leader chia task theo module/thư mục **không giao nhau** (ví dụ: `T01` chỉ sửa `src/auth/**`, `T02` chỉ sửa `src/ui/**`).
   - Những file dùng chung (ví dụ config gốc, router tổng) do Leader trực tiếp xử lý hoặc tách thành task tuần tự có `depends_on`.
3. **Verification Gate tự động trước khi Leader duyệt:**
   - Kiểm tra `git diff --name-only main...agent/<task_id>`: nếu phát hiện bất kỳ file nào nằm ngoài `allowed_paths`, tự động reject về `REWORK` mà chưa cần Leader đọc code.
   - Chạy bộ test + lint + typecheck của task trong chính worktree đó.
4. **Merge tuần tự bởi Leader:**
   - Worker không có quyền merge/push vào `main`.
   - Leader merge từng nhánh đạt chuẩn vào `main`, chạy lại smoke check trên `main`, rồi dọn worktree (`git worktree remove`) trước khi cấp worktree mới từ `main` mới nhất cho task tiếp theo.

---

## 6. Cơ chế Đội ngũ Tự Nâng cấp (2 Tầng)

Kết hợp cơ chế rút kinh nghiệm nhanh (`hermes-agent` / `ECC`) và cổng kiểm định chống thoái hóa (`google-research/harness2`):

### Tầng 1 — Ghi nhật ký kinh nghiệm tức thời (sau mỗi task / mỗi lần `REWORK`)
- Khi xảy ra `REWORK`, test fail hoặc người dùng sửa tay, Leader ghi 1 bản ghi vào `knowledge/lessons.jsonl`:
  ```json
  {
    "id": "L-018",
    "domain": "backend-auth",
    "symptom": "Worker quên kiểm tra hết hạn refresh token",
    "root_cause": "Thiếu test case clock skew trong done_criteria",
    "rule": "Mọi task token auth phải kèm unit test hết hạn và revoke",
    "created_at": "2026-12-15T12:00:00Z"
  }
  ```
- Khi gửi `ASSIGN` mới, Dispatcher tự lọc top 3–5 bài học khớp `domain`/`allowed_paths` để chèn vào context của Worker.

### Tầng 2 — Nâng cấp Skill / Prompt / Tool có Eval Gate (cuối đợt việc)
1. **Propose:** Agent `Improver` đọc `knowledge/lessons.jsonl` và lịch sử `REWORK` → tạo nhánh `upgrade/vN` để sửa `agents/*.md`, bổ sung `knowledge/skills/*` hoặc thêm script kiểm tra trong `verifier`.
2. **Probe (Eval Gate):** Chạy lại bộ kịch bản chuẩn trong `knowledge/evals/` (5–15 task mẫu đại diện cho các lỗi từng gặp) trên cả cấu hình cũ và `upgrade/vN`.
3. **Compose / Merge:** Chỉ merge `upgrade/vN` vào nhánh chính khi tỷ lệ pass **cao hơn** (hoặc bằng nhưng giảm số vòng `REWORK` / token tiêu thụ). Nếu kém hơn thì loại bỏ bản đề xuất.

---

## 7. Cấu trúc Thư mục MVP & Lộ trình 3 Giai đoạn

```text
ai-team/
├── orchestrator/          # Bộ điều phối (Python hoặc Node/TS)
│   ├── board.db           # SQLite: workers, tasks, messages, runs
│   ├── worktree.py        # Tạo / check allowed_paths / merge / dọn Git Worktree
│   ├── dispatcher.py      # Gọi CLI agent (agy / claude / codex) hoặc LLM API
│   └── verifier.py        # Chạy test, lint, scope check trước khi báo Leader
├── agents/                # System prompt & vai trò cốt lõi
│   ├── leader.md
│   ├── worker.md
│   └── improver.md
├── knowledge/             # Tầng tự nâng cấp
│   ├── skills/            # Skill tái sử dụng
│   ├── lessons.jsonl      # Lịch sử lỗi & bài học
│   └── evals/             # Bộ bài test chuẩn để chấm điểm nâng cấp
└── worktrees/             # Thư mục tạm cho từng Worker (thêm vào .gitignore)
```

### Lộ trình triển khai đề xuất
- **Giai đoạn 1 — Core Loop (Tuần 1):** Dựng `board.db`, `worktree` manager, và vòng lặp CLI chạy được luồng `Leader -> ASSIGN -> Worker (QUESTION/ANSWER) -> REPORT -> REWORK/MERGE -> Task tiếp theo` với 2 Workers.
- **Giai đoạn 2 — An toàn & Bền bỉ (Tuần 2):** Bật kiểm tra `allowed_paths`, Verification Gate tự động, timeout/retry và khôi phục phiên từ `board.db` khi khởi động lại.
- **Giai đoạn 3 — Tự nâng cấp (Tuần 3):** Bật `lessons.jsonl` tự động bơm context, agent `Improver` và ít nhất 5 kịch bản Eval trong `knowledge/evals/`.

---

## 8. Hướng dẫn cho AI tiếp nhận tài liệu này

Khi nhận tệp này từ người dùng, **không viết code ngay**. Hãy làm đúng 3 bước sau:
1. Hỏi người dùng để chốt các lựa chọn kỹ thuật còn mở:
   - **Cách chạy Worker:** Dùng CLI coding agent có sẵn (`agy`, Claude Code, Codex CLI...) hay gọi trực tiếp LLM API?
   - **Ngôn ngữ cho Orchestrator:** Python hay TypeScript/Node.js?
   - **Giao diện tương tác:** CLI/Terminal trước hay cần Web UI/Dashboard ngay?
2. Trình bày kế hoạch triển khai chi tiết theo từng bước có tiêu chí kiểm chứng (`Plan -> Verify`) để người dùng duyệt.
3. Sau khi được duyệt mới bắt đầu khởi tạo dự án theo cấu trúc ở Mục 7.
