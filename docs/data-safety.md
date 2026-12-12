# DA1 WiFi Sensing — Data collection, data protection & safety plan v0.1

**Legal basis checked:** Law on Personal Data Protection No. **91/2025/QH15** (passed 26/06/2025, in force **01/01/2026**). Text read on Thư Viện Pháp Luật (English page): <https://thuvienphapluat.vn/van-ban/EN/Bo-may-hanh-chinh/Law-91-2025-QH15-Personal-Data-Protection/665440/tieng-anh.aspx>. Article numbers below come from that page. We are students, not lawyers: the data-protection lead re-reads the articles before the first recording session.

> **How it works (5 lines)**
> 1. WiFi CSI does not show faces, but once we know *who* was in the room *when*, it becomes personal data, so we treat it as personal data.
> 2. Before any recording, each participant signs a written consent that names the purpose, data, team and their rights (Art. 9). Silence is never consent.
> 3. In the dataset people appear only as codes (P01, P02…). The name ↔ code key lives in one encrypted file held by the data-protection lead.
> 4. Data stays on encrypted team storage, never in the public GitHub repo, and is deleted at the end of the project or when a participant asks.
> 5. Physical safety: low-voltage USB devices only, nodes mounted away from moving machines and walkways, and the system is advisory, never a safety function.

## 1. What data we collect

| Data | Example | Personal data? | Why we need it | Where stored | Kept until |
|---|---|---|---|---|---|
| Raw CSI frames | `.jsonl` from rx1/rx2 | **Yes, treated as personal** when linked to a session with known participants (Art. 2: data that "helps identify" a person) | Train and test the classifier | Encrypted team drive, local folder `data/raw/` (git-ignored) | Project end (31/01/2027) + 30 days, then deleted |
| Session labels | `P03, 2027-01-05 14:02:10–14:04:10, motion` | Yes (pseudonymised) | Ground truth | Same encrypted drive | Same as raw CSI |
| Consent forms | Name, signature, date | Yes | Proof of consent (Art. 9) | Paper in locked drawer + scan in encrypted folder | Until all linked data is deleted |
| Pseudonym key | `P03 = Nguyễn Văn A` | Yes | Find data to delete on request | **One** encrypted file, data-protection lead only | Deleted together with the data |
| Synthetic data | `samples/sample_10s.jsonl` | **No** (generated) | Development and tests | GitHub repo | No limit |
| Zone state events | `z1 motion 0.93` | Only if combined with a roster; we don't combine | Dashboard, demo | SQLite on gateway | 30 days rolling |

**Not collected (by design):** no camera, video, audio or photos (avoids image/biometric data with extra safeguards, Art. 31); no names in file names; no MAC addresses of other people's phones (RX nodes **only keep packets from our own TX MAC**); no identifying people by gait or body shape (we only detect *empty / presence / motion*).

## 2. Consent (Art. 9, withdrawal Art. 10)

What Law 91/2025 asks for, and what we do about it:

| Requirement (paraphrased) | Our action |
|---|---|
| Consent is voluntary and informed: type of data, purpose, who processes it, the person's rights (Art. 9) | Information sheet + consent form below, read aloud before signing |
| Clear, specific, **separate for each purpose**, in a form that can be printed or verified (Art. 9) | Separate tick boxes: (a) take part in recording, (b) use for training/testing, (c) anonymised data in the public demo/report |
| Silence or no answer is **not** consent (Art. 9) | Only a signed form counts; no form = no recording |
| Withdrawal must be in writing, possibly electronic; withdrawal does not undo earlier processing (Art. 10) | Participant emails the team; we delete their data within 7 days and confirm in writing |
| Workplace monitoring must be lawful and employees informed (Art. 25(3)) | For any later factory pilot: written notice to all workers in the zone + employer approval **before** installing nodes |

**Consent form (bilingual, 1 page) — template**

> **Đồng ý tham gia thu thập dữ liệu WiFi Sensing / Consent to WiFi sensing data collection**
> Dự án / Project: DA1 WiFi Sensing, Team 2, WASH 2 (AIVOS × HaUI). Liên hệ / Contact: *(data-protection lead, email)*
> Dữ liệu / Data: tín hiệu WiFi (CSI) trong phòng, thời gian, nhãn hoạt động (đứng/đi). **Không** quay phim, chụp ảnh, ghi âm. / WiFi CSI in the room, time, activity label. **No** video, photo or audio.
> Mục đích / Purpose: huấn luyện và kiểm thử mô hình phát hiện người trong khu vực / train and test a zone-presence model.
> ☐ (a) Tôi đồng ý tham gia buổi ghi dữ liệu / I agree to take part in the recording.
> ☐ (b) Tôi đồng ý dữ liệu được dùng để huấn luyện/kiểm thử / I agree my data is used for training/testing.
> ☐ (c) Tôi đồng ý dữ liệu đã ẩn danh được dùng trong báo cáo/demo công khai / I agree that anonymised data is used in public reports/demos.
> Quyền của tôi / My rights: được biết, rút lại đồng ý, xem, sửa, yêu cầu xóa dữ liệu bất cứ lúc nào bằng email / to be informed, withdraw consent, view, correct, or ask for deletion at any time by email (Art. 4, Art. 10).
> Lưu trữ / Storage: mã hóa, chỉ nhóm dự án truy cập, xóa trước 02/03/2027 / encrypted, team only, deleted by 02/03/2027.
> Họ tên / Name: ________ Ký / Signature: ________ Ngày / Date: ________

## 3. Anonymization / de-identification (Art. 2, Art. 14)

1. Each participant gets a code (P01, P02…) at signing. Only the code appears in data, labels and file names.
2. The key file (code ↔ name) is stored encrypted by the data-protection lead only, separate from the data.
3. **Before sharing any dataset** (report, demo, other teams): remove the key, round timestamps to the session start (relative time only), remove the `site` field if it reveals a real company, and merge participants so no single person's session can be picked out.
4. Law 91/2025 says de-identified data is no longer personal data (Art. 2), and re-identification is prohibited unless the law allows it (summary of Art. 2(11) / 14(6) on the page above). Team rule: **nobody tries to re-identify participants.**
5. The public repo contains **only synthetic data**. `.gitignore` blocks `data/raw/` (already in the repo) and, added with this assignment's PR, `consent/`, `*.key` and `*.jsonl` outside `samples/`.

## 4. Storage, access and deletion (Art. 3, Art. 14, Art. 23)

| Topic | Rule |
|---|---|
| Location | One encrypted folder (BitLocker on the team laptop or a VeraCrypt container); gateway disk encrypted if a Pi is used |
| Access | Data & ML lead + data-protection lead only; MQTT broker with passwords + ACL; no raw data in chat apps or personal clouds |
| Keep only as long as needed (Art. 3, Art. 14) | Raw + labels: until project end (31/01/2027) + 30 days → delete by **02/03/2027**. State events: 30 days rolling |
| Deletion on request (Art. 4, Art. 14) | Within 7 days, confirmed in writing; deletion is secure (delete + empty trash + remove from backups) |
| Breach (Art. 23(1)) | If data leaks: stop collection, tell the mentor the same day, and notify the competent authority **within 72 hours** as the law requires (the mentor/HaUI decides who files). Write an incident note |
| Fines (Art. 8) | The page lists maxima such as 3 billion VND for general violations (individuals: half). We follow the plan so this never applies |

## 5. Physical, electrical & lab safety plan

| Hazard | Control |
|---|---|
| Electrical | Only 5 V USB-powered boards and adapters with CE/CR marks; no mains wiring by students; unplug before moving nodes |
| Trip / fall | Cables taped down or routed along walls; nodes on tripods outside walkways; label "WiFi sensor — do not touch" |
| Moving machinery | Nodes mounted **outside** the machine's swept area; never enter a running robot/CNC cell to place a node; follow the lab's lock-out rules |
| Radio interference | Fixed channel on our own AP/SSID; never connect nodes to factory control networks; stop if other equipment reports WiFi problems |
| Misuse of the output | Dashboard and andon labelled **"Advisory only — not a safety device"**; certified light curtains / e-stops remain the safety function |
| Lab rules | Work only in the HaUI lab during booked hours (lab availability **Unverified**); at least 2 team members present during recording sessions |

### Checklist before every recording session
- [ ] Signed consent forms for every participant (all 3 boxes read aloud)
- [ ] Participant codes assigned; no names in file names
- [ ] RX MAC filter = our TX only; correct channel
- [ ] Cables taped, nodes outside walkways and machine areas
- [ ] Data saved straight into the encrypted folder
- [ ] Session sheet filled in: date, code, node positions (m), activity schedule
