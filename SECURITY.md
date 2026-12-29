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
- Phone and id formats are matched by pattern. Doubtful numbers are hidden, but unknown formats can
  be stored as written.
- The ledger keeps the path of each original file, including a person's name if the file name has one
  (see [LEGAL.md](docs/LEGAL.md#personal-data)).
- REB does not defend an AI agent against instructions hidden in the documents it reads. This
  has not been tested.

## Limiting what an agent can reach (MCP)

An agent can be misled by text in a document it reads, so the server limits it:

- `render_report` and `render_blueprint` write only inside the workspace, never into `.reb/`, and do not
  replace an existing file unless the call says `overwrite=true`.
- Set `REB_READ_ROOTS` in the server's environment to the folders it may ingest from, separated like
  `PATH` (`:` on Linux and macOS). Without it, any file your user account can read can be ingested.
- The agent chooses the `workspace` of each call. REB does not restrict that choice, so these limits
  protect against accidents and simple tricks; they are not a sandbox.

The crawler reads public addresses only. It checks the address it actually connects to, on every
request and redirect, and refuses private, loopback, NAT64 and 6to4 ones.

- `REB_ALLOW_PROXY=1` allows crawling through the computer's HTTP proxy. The proxy then makes the
  connection, so REB cannot check the final address.
- `REB_ALLOW_PRIVATE_HOSTS=1` turns the address check off, for a site on your own network.

For the maintainer: private reports work only after you switch on **Settings → Advanced
Security → Private vulnerability reporting**.
