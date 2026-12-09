# Product Owner guide

You decide **what** gets built and **in what order**. The team and their AI
assistants work out **how**.

Everything you do happens in the browser, on the project's board: GitLab,
GitHub or Azure DevOps. You never need git, a terminal or a code editor.

![A simplified GitLab issue board with six columns. Numbered markers show the Product Owner's four actions: new issue, filter by needs-po, drag to set priority, accept with a thumbs-up](img/po-gitlab-board.svg)

## The board in one minute

Every piece of work is a card. Cards move left to right:

| Column | What it means | Your part |
|---|---|---|
| **Inbox** | New ideas and requests, not looked at yet | You put things here |
| **Shaping** | The team is turning a request into small, testable stories | Answer their questions |
| **Todo** | Ready to build, no open questions | **Set the order** |
| **In Progress** | Someone is building it | Nothing, just watch |
| **In Review** | Built, being checked | **Accept it** |
| **Done** (Closed on GitLab) | Finished | Nothing |

Labels on cards you'll see:

- **`needs-po`**: the team is waiting for **your** answer.
- **`type:request`**: raw input, like an idea or a complaint.
- **`type:story`**: a small piece of work with a clear result.
- **`ai-draft`**: written by an AI assistant and not yet checked by a person.
- **`blocked`**: stuck. The comments say why.

## Your four steps

### 1. Bring work in

Write what you want the way you'd explain it to a colleague. Rough is fine:
the team comes back with questions.

- **GitLab:** **Issues → New issue**, then choose the **Request** template.
- **GitHub:** **Issues → New issue → Request**.
- **Azure DevOps:** **Boards → Work items → New Work Item → Issue**. Add the
  tags `aidlc` and `stage:Inbox`. Without the `aidlc` tag the team's tools
  won't see it.

The form asks four things: what problem we're solving and for whom, what
should be possible afterwards, how we'll know it worked, and how urgent it is.

**For a longer document** (a PRD, meeting notes, a spreadsheet), open the
`inbox/` folder in the repository's web page, click upload, and add the file.
The team turns it into requests and stories.

### 2. Answer questions

Filter the board by the label **`needs-po`** (on GitLab, type `needs-po` in
the filter bar). For each card:

1. Open it and read the question in the comments.
2. Reply in a comment. A short answer is fine.
3. Remove the `needs-po` label so the team knows you've answered.

Questions block the work, so try to answer within a day or two.

### 3. Set the order

Drag cards up and down in **Todo**. The card at the top gets built next.

If a card no longer looks right, drag it back to **Shaping** and leave a
comment saying why.

### 4. Accept finished work

Cards in **In Review** that change something users can see are waiting for
you. Open the card, read its **acceptance criteria** (the numbered list
`AC1`, `AC2`, … that says what "done" looks like), and check the result.

- If it matches: comment **👍** (or "accepted").
- If it doesn't: comment with what's wrong. The team fixes it before it's
  finished.

## Staying informed

Once a week the team sends you a short, plain-language status: what moved,
what's stuck and what needs you. "Needs you" always comes first.

A 30-minute weekly meeting with the team is enough: walk through Shaping and
Todo from top to bottom, answer open questions, and reorder Todo.

## Questions about the process?

Ask the team. If you use an AI assistant that can see the repository (Claude,
for example), you can also ask it "teach me aidlc, I'm the Product Owner".

## What you don't need to do

- Move cards forward. The team and their assistants do that.
- Write technical details. Describe the problem and the result you want.
- Split work into pieces. The team does that and checks the pieces with you.

For the full process (stages, checklists, rules for the team), see
[process.md](process.md).
