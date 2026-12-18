# subtrap

**Find the subscriptions hiding in your bank statement.** The free trial that quietly
turned paid. The gym you stopped going to. The price that crept up three times.

```
$ subtrap statement.csv

  subtrap found 6 active subscription(s)

  Adobe                     59.99 monthly   =   719.88/yr  trial turned paid
                         cancel: https://account.adobe.com/plans
  Planet Fitness            24.99 monthly   =   299.88/yr
  Netflix                   17.99 monthly   =   215.88/yr  price went up 15.49 -> 17.99
                         cancel: https://www.netflix.com/cancelplan
  Spotify                   11.99 monthly   =   143.88/yr
  Dropbox                  119.88 yearly    =   119.88/yr
  Apple                      2.99 monthly   =    35.88/yr

  Total: 1,535.28 a year (127.94 a month)
```

## Why

- **Private.** Your statement never leaves your computer. No account, no bank login,
  no server, no dependencies. Read the code; it's a few hundred lines.
- **Works with any bank.** Export CSV, OFX or QFX from your bank or card website and point
  subtrap at it. It figures out the CSV columns (Date / Posted Date, Amount / Debit+Credit,
  negative or positive charges, `$`, parentheses...).
- **Catches the sneaky stuff:** trials that turned paid, price hikes, yearly renewals
  you forgot about, and subscriptions that already stopped.
- **Tells you where to cancel** for common services.

## Install

```
pip install git+https://github.com/hacker20028/subtrap
subtrap my-statement.csv            # or several files: subtrap jan.csv feb.csv
subtrap my-statement.csv --json     # for scripts
subtrap my-statement.csv --html report.html   # open it in your browser
subtrap my-statement.csv --ics renewals.ics   # calendar reminder 3 days before each renewal
subtrap statement.ofx next.qfx      # different statement formats can be combined
```

Tip: export **3 or more months**; a year finds the annual renewals too.

OFX/QFX imports read posted bank and card transactions from OFX 1.x SGML or 2.x XML files.
They use the statement's posted date and treat negative amounts as charges; `--dayfirst` and
`--charges-positive` only affect CSV inputs. Currency conversion and investment records are not supported.

Try it without your own data: `subtrap examples/sample.csv`

## Roadmap

- [ ] More merchants and cancel links (help wanted, it's a one-line PR)
- [x] OFX/QFX files
- [ ] PDF statements
- [ ] Non-USD currencies and locale date formats out of the box
- [x] A simple HTML report you can open in a browser
- [x] Reminder file (.ics) before each renewal
- [ ] "Duplicate services" warnings (three music apps?)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). New merchants are the best first PR.

---

Built by Aryan ([@hacker20028](https://github.com/hacker20028)).
MIT licensed.
