# GitHub Release Checklist

## Before Push

- [x] pytest passed
- [x] Streamlit UI verified
- [x] README complete
- [x] screenshots added
- [x] sample outputs safe
- [x] no API keys
- [x] no `.env` files
- [x] no private user data
- [x] no unnecessary absolute local paths
- [x] `.gitignore` verified
- [x] LICENSE included
- [x] CHANGELOG included
- [x] PUBLIC_SHOWCASE_MANIFEST included

These checks describe the current local release candidate. Re-run them immediately before any future push.

## GitHub Release Steps

1. Create a new GitHub repository named `IdeaScoreAgent`.
2. Add remote `origin`.
3. Push the local `main` branch.
4. Open the repository page.
5. Verify README renders correctly.
6. Verify all six screenshots render correctly.
7. Verify public-safe sample outputs are visible.
8. Confirm no sensitive files are exposed.
9. Add the About description.
10. Add repository topics.

## Suggested About Description

AI dashboard for scoring AI skills, startup ideas, and business opportunities with rule-based analysis, portfolio-friendly reporting, and Streamlit UI.

## Suggested Topics

- `python`
- `streamlit`
- `ai-agent`
- `business-analysis`
- `opportunity-scoring`
- `portfolio-project`
- `dashboard`
- `automation`
- `idea-validation`
- `product-thinking`

## Current Remote Status

GitHub CLI was not installed during IdeaScoreAgent-004. No remote repository was created and no push was performed. Complete the steps above only after installing/authenticating GitHub CLI or creating the repository manually.
