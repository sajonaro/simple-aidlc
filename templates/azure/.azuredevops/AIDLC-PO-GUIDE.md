# For the Product Owner: adding work in Azure Boards

Azure DevOps has no request forms in the repo, so create requests directly:

1. **Boards → Work items → New Work Item → Issue** (or the type your team set
   as `request` in `.aidlc/config.json`).
2. Title: what you want, in plain words.
3. Description: answer these, rough is fine:
   - What problem are we solving, and for whom?
   - What should be possible when this is done?
   - How will we know it worked?
   - How urgent is it?
4. Attach PRDs, screenshots, notes.
5. Tags: `aidlc` and `stage:Inbox`. Without the `aidlc` tag the team's tools
   will not see it.

Questions for you carry the tag `needs-po`: answer in the Discussion, then
remove the tag.
