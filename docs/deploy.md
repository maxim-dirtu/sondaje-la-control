# Deploying the public site: owner setup checklist

**Task:** T-050 · **Decision:**
[ADR-0019, public web stack](decisions/0019-public-web-stack.md) (D2–D4, D7)
· **Used by:** T-052 (deploy workflow), T-053 (preview access), T-058
(counts), T-059 (go-live)

The site is a folder of static files built from `build/` and uploaded to
**Cloudflare Pages** (free plan) by a GitHub Actions workflow. The owner
creates every account, token and secret; agents write the code and never see
a token. **No secret goes into the repository**, an issue, a pull request
or a chat.

The deploy workflow is `.github/workflows/deploy.yml` (T-052; how it runs:
the last section, and [docs/ux/site.md](ux/site.md)). Nothing is deployed
until the owner has done steps 1–6 and runs it. Steps 8–11 wait for the
domain (Q1) and launch.

Cloudflare's dashboard labels below were read on 2026-12-02 and can change;
the linked pages describe each step.

## Part A: before the first deploy (T-052)

### 1. Cloudflare account
1. Sign up at <https://dash.cloudflare.com/sign-up> with an address you
   control long-term.
2. Enable two-factor authentication (My Profile › Authentication).
3. Stay on the **Free** plan; nothing in this checklist needs a paid plan.

### 2. Create the Pages project (Direct Upload)
The project must be a **Direct Upload** project: GitHub Actions builds the
site, and Cloudflare only stores and serves it. Do not connect the
repository through Pages' Git integration.

- **Option A (command line, needs Node.js):**
  ```powershell
  npx wrangler login
  npx wrangler pages project create sondaje-la-control --production-branch=main
  ```
- **Option B (dashboard):**
  1. Go to Workers & Pages › Create › Pages › **Upload assets**.
  2. Name the project `sondaje-la-control`.
  3. Upload a folder that holds one `index.html` file with a single line,
     for example `<!doctype html><meta name="robots" content="noindex"><title>Sondaje la Control</title><p>În curând.</p>`.
  4. T-052 replaces it with the generated placeholder on the first run.

The project name becomes the default domain
`https://sondaje-la-control.pages.dev`. If the name is taken, choose another
and give it to the coordinator. It is not secret. Docs:
<https://developers.cloudflare.com/pages/get-started/direct-upload/>.

### 3. Note the account ID
Workers & Pages (or any zone's Overview) shows the **Account ID** in the
right-hand column. It is not a password, but store it as a secret like the
token (step 5), as Cloudflare's guide does.

### 4. Create the deploy token
1. Go to My Profile › **API Tokens** › Create Token › **Custom token** ›
   Get started.
2. Name: `github-deploy-sondaje`.
3. Permissions: **Account › Cloudflare Pages › Edit**, and nothing else.
4. Account resources: Include › your account only.
5. Optionally set an expiry date and note it in your calendar.
6. Create the token and **copy it once**: it is shown only once. Do not save
   it in any file in the repository.

Docs: <https://developers.cloudflare.com/pages/how-to/use-direct-upload-with-continuous-integration/>.

### 5. GitHub environments and secrets
In the repository: Settings › **Environments**.

1. Create the environment **`preview`**.
   - Deployment branches and tags: Selected branches › `main`.
2. Create the environment **`production`**.
   - Deployment branches: `main` only.
   - **Required reviewers:** yourself. Every public deploy then waits for
     your approval.
3. In **each** of the two environments, add the environment secrets:
   - `CLOUDFLARE_API_TOKEN`: the token from step 4.
   - `CLOUDFLARE_ACCOUNT_ID`: the ID from step 3.
4. Settings › Secrets and variables › Actions › **Variables** (repository
   level, not secret):
   - `CLOUDFLARE_PAGES_PROJECT` = `sondaje-la-control` (or your project
     name).

### 6. Invitation-only access to the pre-launch preview
The pre-launch site is deployed to `https://prelaunch.<project>.pages.dev`,
which is a preview deployment. Cloudflare Access lets only invited email
addresses open it, after a one-time code sent by email (ADR D4).

1. **Zero Trust onboarding** (once):
   1. In the dashboard, select **Zero Trust**.
   2. Choose a team name.
   3. Choose the **Free** plan (up to 50 users).
   4. Cloudflare asks for payment details even for the Free plan, but does
      not charge them.

   Docs: <https://developers.cloudflare.com/cloudflare-one/setup/>.
2. **Login method:** Zero Trust › Settings › Authentication › Login methods
   › Add › **One-time PIN**
   (<https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/>).
3. **Protect the previews:** Workers & Pages › your project › Settings ›
   General › **Enable access policy**
   (<https://developers.cloudflare.com/pages/configuration/preview-deployments/#customize-preview-deployments-access>).
4. **Who may enter:**
   1. Go to Zero Trust › Access › Applications, open the application that
      step 3 created, and edit its policy.
   2. Action **Allow**; Include › **Emails**: your own address.
   3. During the right of reply (T-053), add each pollster contact's
      address. Remove them when the period ends.

If you do not want to give payment details, tell the coordinator. The
fallback is an unlisted link with a random suffix and `noindex`, which
keeps the preview out of search engines but not away from anyone who has
the link (ADR D4).

### 7. First deploys, and the check after them
1. Actions › **Deploy site** › Run workflow, branch `main`, target
   **`placeholder`**. The run waits for your approval (environment
   `production`); approve it. Production then shows the "În curând" page,
   which replaces the one-line page of step 2.
2. Run it again with target **`prelaunch`** (environment `preview`, no
   approval needed). The summary of the run shows the preview URL.
3. Tell the coordinator the URL of step 2; it goes into the T-052 Log.

Then, in a private browser window:

- `https://prelaunch.<project>.pages.dev/` asks for an email address and a
  code. If it opens without a login, the alias is not covered: stop and tell
  the coordinator before any link is sent.
- After the login, every page shows the banner "Previzualizare internă,
  nepublică" and the grades carry "uz intern".
- `https://<project>.pages.dev/` shows only the placeholder.
- `curl -I https://<project>.pages.dev/` shows `x-robots-tag: noindex`.
- `curl -I https://prelaunch.<project>.pages.dev/institute` (with the
  Access cookie, or from the dashboard's deployment view) answers `301` to
  `/institute/`, and an unknown path answers `404`.

## Part B: before launch (T-058, T-059)

### 8. Domain (PLAN Q1)
1. Buy the domain at any registrar (or Cloudflare Registrar).
2. Add it to Cloudflare as a site on the **Free** plan.
3. At the registrar, change its nameservers to the two that Cloudflare
   shows. Wait until the site is **Active**.

The DNS must be on Cloudflare: it is required for an apex domain, and for
the script-free counts of T-058 (ADR D7). Docs:
<https://developers.cloudflare.com/dns/zone-setups/full-setup/setup/>.

### 9. Attach the domain to the project
1. Workers & Pages › your project › **Custom domains** › Set up a custom
   domain.
2. Enter the domain; Cloudflare adds the DNS record and the HTTPS
   certificate.

Docs: <https://developers.cloudflare.com/pages/configuration/custom-domains/>.

### 10. Tell the build the new origin
Add the repository variable `SITE_ORIGIN` = `https://<domain>`. T-059
rebuilds with it; the routes do not change.

### 11. Read-only token for the counts (T-058)
1. Create a custom token with **Zone › Analytics › Read**, for this zone
   only.
2. Store it as `CLOUDFLARE_ANALYTICS_TOKEN` in a GitHub environment named
   `analytics`.
3. Leave two settings **off**, because each one would break Q6 (no script,
   no cookies):
   - **Web Analytics** on the Pages project (Metrics tab): it injects a
     script.
   - **Bot Fight Mode** (Security › Bots): it can set a cookie.

## How a deploy runs (T-052)

| Target | How to start it | Goes to | Who can see it |
|---|---|---|---|
| `prelaunch` (default) | Actions › Deploy site › Run workflow on `main`, target `prelaunch` | `prelaunch.<project>.pages.dev` (environment `preview`) | Invited emails (step 6) |
| `placeholder` | Same, target `placeholder` | Production: `<project>.pages.dev` (environment `production`, waits for your approval) | Everyone: one "În curând" page, `noindex` |
| `public` | Same, target `public`, only at T-059; after T-059 also every push to `main` | Production: `<project>.pages.dev`, later the domain (environment `production`, waits for your approval) | Everyone |

The workflow runs on `main` only. It builds everything from the committed
data with uv (`validate`, `pipeline`), and for `public` also runs the
right-of-reply gate (`reply-check --publication`) and the wording scan. It
then builds the site, runs `sondaje site-check` (links, no third-party
request, the mode, accessibility, budgets, host limits), and uploads only if
every step passes. A `public` build also needs every route recorded in the
route ledger (`sondaje site --mode public --record-routes`, committed before
the run; [site.md](ux/site.md)). After a `public` deploy, the coordinator
fills `published_date` and `data_version` of every pending row of
`data/changelog/changelog.csv` with the deploy's date and the version in the
footer (DATA_MODEL.md §12; T-059 does it for the launch entry). To undo a
public deploy:

- go to Workers & Pages › your project › Deployments, open an earlier
  production deployment, and select **Rollback**; or
- run the workflow on an earlier commit, or with target `placeholder`
  (T-059 tests this path).

## Secret hygiene
- **Rotate a token:** create a new one, update the GitHub secret, then
  delete the old token in Cloudflare.
- **If a token leaks** (pasted somewhere, committed): delete it in My
  Profile › API Tokens at once, then create a new one.
- Agents never need the token. Local deploys are not part of the process.
  If you ever run `wrangler` locally, `wrangler login` keeps its credentials
  outside the repository, and `.env` files are git-ignored.
