# Product Owner guide

You decide **what** gets built and **in what order**. The team works out
**how**. Everything happens in the browser, on the project's board. No git, no
terminal.

![A simplified GitLab issue board with six columns. Numbered markers show the Product Owner's four actions: new issue, filter by needs-po, drag to set priority, accept with a thumbs-up](img/po-gitlab-board.svg)

## Your four steps

1. **Bring work in.** Open a new issue and pick the **Request** form. Write it
   the way you'd tell a colleague; rough is fine. No **Request** form? Your
   team installed aidlc without it: write a plain issue and add the labels from
   the table below, or the team won't see it. For a long document (PRD,
   notes), upload it into the repo's `.aidlc/inbox/` folder instead.
2. **Answer questions.** Filter the board by the label **`needs-po`**. Reply in
   a comment, then remove the label. Questions block the work, so try to answer
   within a day or two.
3. **Set the order.** Drag cards up and down in **Todo**: the top one is built
   next. If a card no longer looks right, drag it back to **Shaping** and say
   why.
4. **Accept finished work.** Cards in **In Review** that users will notice wait
   for you. Check the result against the card's numbered list (`AC1`, `AC2`, …),
   then comment **👍**, or say what's wrong.

That's all. The team moves cards forward, splits the work and writes the
technical details. Once a week they send you a short status, with "needs you"
first.

<details><summary><b>Where to click, per host</b></summary>

| | Bring work in | Filter by `needs-po` |
|---|---|---|
| **GitLab** | Issues → New issue → template **Request** (no form: labels `type:request` and `stage::Inbox`) | type `needs-po` in the board's filter bar |
| **GitHub** | Issues → New issue → **Request** (no form: label `type:request`) | type `label:needs-po` in the board's filter bar |
| **Azure DevOps** | Boards → Work items → New Work Item → **Issue**, then add the tags `aidlc` and `stage:Inbox` (without `aidlc` the team won't see it) | filter the board by tag `needs-po` |

To upload a document: open the `.aidlc/inbox/` folder in the repository's web page and
use **Upload file**.
</details>

<details><summary><b>What the columns and labels mean</b></summary>

| Column | Means |
|---|---|
| **Inbox** | new, not looked at yet |
| **Shaping** | the team turns it into small, testable pieces and may ask you questions |
| **Todo** | ready to build; **you set the order** |
| **In Progress** | someone is building it |
| **In Review** | built and being checked; **you accept it** |
| **Done** | finished (called Closed on GitLab) |

Labels: **`needs-po`** waits for your answer; **`blocked`** is stuck (the
comment says why); **`ai-draft`** was written by AI and not yet checked by a
person; `type:request` and `type:story` say what kind of card it is.
</details>

Questions about the process? Ask the team, or ask an AI assistant that can see
the repository: "teach me aidlc, I'm the Product Owner".
