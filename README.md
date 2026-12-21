# Overleaf Watcher

Keep track of your research projects, papers and students in one window, and get
emails when something needs you.

- **A desktop window** where you pick a project and see or edit everything about it:
  type, stage, journal, people, notes, a history log ("Submitted to X", "Rejected by Y:
  scope"), its reminders and its notifications.
- **Reminders by email.** "Check for a response in 3 months", "Meet the student about
  the next stage on Jan 10", once or repeating every N months until you mark them done.
- **Overleaf change alerts by email.** Every 3 hours it checks your Overleaf projects.
  When a co-author changes one, you get an email saying who changed it and exactly what
  changed, with removed text shown as `[-like this-]` and added text as `{+like this+}`.

Everything runs on GitHub, for free, even when your computer is off. Your data lives in
your own **private** GitHub repository. Only the window's code is public.

## What you need

- A **GitHub account** (the free plan is enough).
- For Overleaf change alerts: **Overleaf Git access**, an Overleaf premium feature. It
  works on a project when the project's **owner** has a premium plan (individual, group
  or institutional). Everything else works without it.

## Setup (about 15 minutes, once)

### 1. Make your own private copy
On this repository's page, click **Use this template → Create a new repository**.
Name it e.g. `overleaf-watcher`, and choose **Private**.

### 2. Overleaf token (only for change alerts)
In Overleaf: **Account → Account settings → Git integration → Generate token**.
Copy it. Then in your new repository: **Settings → Secrets and variables → Actions →
New repository secret**. Name: `OVERLEAF_TOKEN`, Secret: paste the token.
Don't put the token in any file or chat.

### 3. Get the emails
On your repository's page, click **Watch → All Activity**, and check that email is on in
GitHub **Settings → Notifications**.

### 4. Open the window
Open the window's address (see **Window address** at the top of the template's page,
usually `https://<template-owner>.github.io/overleaf-watcher/`).
It asks for your repository name and a GitHub token for the window, with step-by-step
instructions on screen. That token is different from the Overleaf one: it lets the window
read and save your projects.

### 5. Put it on your desktop (Microsoft Edge)
With the window open in Edge: **… menu → Apps → Install this site as an app**.
Tick **Create desktop shortcut**. From now on, double-click the icon and it opens in
its own window. (In Chrome: **… → Cast, save and share → Install page as app**.)

### 6. Add your projects
Click **+ New project**. For Overleaf alerts, paste the project's link
(`https://www.overleaf.com/project/...`). Click **Save** (or Ctrl+S).
Saving also starts a check, so within a few minutes you get a
"now watching" email for each newly linked Overleaf project.

## Everyday use

- **Something happened** (submitted, rejected, student finished a chapter): open the
  project, change the stage and/or add a line to History, and Save. Stage changes are
  added to History automatically.
- **Set a reminder:** in the project, write what to do, pick a date (or click
  "In: 3 months"), choose whether it repeats, Add, Save.
- **A reminder arrived and you handled it:** click **Done** (it stops repeating), and
  **Dismiss** the notification.
- **Overview** shows all notifications and everything coming up.
- **Archive** a finished project to pause its reminders and keep it out of the list.
- **Settings → Ignore my own Overleaf changes:** your name or email as Overleaf shows
  it, so you aren't alerted about your own edits.
- **Check now** asks GitHub to check straight away instead of waiting.

## Good to know

- Overleaf creates Git versions in batches, so an alert can group several edits and may
  arrive up to about 3 hours after the change.
- If a project can't be read 4 times in a row (expired token, lost access, owner without
  premium), you get one "can't read" email.
- Overleaf comments and tracked changes that aren't accepted yet don't appear in alerts.
- The window's GitHub token is stored only in that browser on that computer. Give it
  access to your watcher repository only. To change it: Settings → Change repository or
  token. Fine-grained tokens expire; the window tells you when to make a new one.
- Your data is in `data/projects.json` in your private repository. You can also edit it
  directly on GitHub.
- To check more or less often, change the `cron` line in `.github/workflows/watch.yml`
  (`17 */3 * * *` means every 3 hours).

## For the template owner: publishing the window

The window is the single page in `docs/`. To publish it: in the **public** template
repository, **Settings → Pages → Deploy from a branch → main → /docs**. Its address
appears there after a minute. Put that address in the repository's description so
others can find it. The page contains no data; it only talks to each user's own
repository with their own token.

You can also open `docs/index.html` directly from your computer; it works the same, but
can't be installed as an app with an icon.
