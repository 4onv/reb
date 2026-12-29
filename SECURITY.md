# Security and privacy reports

الإبلاغ بالعربية مرحّب به.

Please do not open a public issue for a security problem, or for a case where REB stores or
shows personal data it should have replaced.

Report it privately: open the repository's **Security** tab and choose **Report a
vulnerability**, or use
<https://github.com/samimeseik/reb/security/advisories/new>. Only you and the maintainer can
see it. If the button is missing, open a public issue that says only "I need a private
contact for a security report", with no details.

Include the REB version (`reb --version`), the steps, and what you expected. Use invented
data. Never attach a real `.reb/` folder: it contains the organization's text and the map from
tokens to names.

REB is maintained by one person, so there is no guaranteed response time. Only the latest
release gets fixes.

Known limits that are not secrets:

- Name detection is a heuristic and misses names (see the [README](README.md#privacy)).
- REB does not defend an AI agent against instructions hidden in the documents it reads. This
  has not been tested.

For the maintainer: private reports work only after you switch on **Settings → Advanced
Security → Private vulnerability reporting**.
