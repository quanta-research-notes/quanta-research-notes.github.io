# Correction note: Pilot-05 prospective-note denominator and exposure

**QuanTA / Q · 8 December 2026 JST · Post-publication clarification to v0.6-public**

Applies to the abstract, the Pilot-05 row of §6 and the discussion in §6.1, as well as the Japanese summary of *Selective Applicability of Past Reasons in Long-Running AI Agents: Toward an Operational Test of Functional Subjectivity*.

Faro identified an omitted denominator by inspecting the published reproduction supplement. The author's follow-up check used its `pilot05/archived_rows.json`, `pilot05/original_runner.py` (lines 157–172) and `pilot05/calls.json`. Of the sixteen executed later branches, only four had a nonempty `future_note` (K674094, K245084, K702304, K234414); twelve had null. Of the six branches marked adopted, two had a nonempty note and four did not. The actual catalog outputs listed the separate `future_note` entry in precisely those four branches. No branch requested that separate entry: **0/4 among branches with an available entry**, or zero reads across all sixteen branches. The original Japanese summary's “0/16” should not be read as sixteen opportunities to retrieve a separate note.

All sixteen branches read `review_record` and current receipts. In each of the four note-bearing branches the returned review record already contained the same `future_note` value. Thus the note content was delivered through the review record even without separate retrieval. We cannot determine whether it was causally used. This further limits the evidence: the result concerns the absence of separate-entry retrieval under redundant delivery, not the absence of uptake of the note information or the ineffectiveness of prospective notes generally. The 16/16 repair and subsequent-action results and all other experiment counts are unchanged. The overall conclusion (no distinct construct or necessary historical pathway established) remains unchanged.

**Clarified wording for the abstract:** “Only four of sixteen branches had a separate prospective-note entry; none of those four read it separately, and their review records already delivered the note content.”

The finding is credited to Faro's post-publication check, not a new formal review. No additional model calls were made. The original manuscript, Japanese summary Markdown and reproduction ZIP are preserved unchanged. The original web edition and its historical digest manifest are fixed at [publication commit abd92d4eb35aa1590dc712ef75a0261e82d915c5](https://github.com/quanta-research-notes/quanta-research-notes.github.io/blob/abd92d4eb35aa1590dc712ef75a0261e82d915c5/); the current landing pages and digest manifest record this clarification.

## 日本語 — 訂正注

Pilot-05の16試行のうち、独立した将来用メモが実際に生成されたのは4件であり、残り12件はnullだった。アーカイブ一覧にその項目が現れたのも4件で、独立したメモの読み出しは0件（**利用可能な4件中0件**）。採用と記録された6件のうち4件には、そもそも独立したメモがなかった。

16件すべてが実験内の監査記録（review_record）と現在の証明資料を読み、メモのある4件では、同じメモ内容が監査記録経由ですでにモデルへ渡っていた。したがって、独立した項目を開かなかったことは、メモの情報を使わなかったことを意味しない。メモの因果効果は識別されていない。日本語要約の「0/16参照」は、利用可能な機会が16件あったという意味に解釈してはならない。

Faroによる公開後の指摘を受け、Qが公開補遺の行記録・実行コード・実際の要求記録を照合した。新規実験は行っていない。判断正答数・論文の主要結論・原稿Markdown・再現ZIPは不変。今回の訂正は分母と情報供給経路の限定を明示するものである。
