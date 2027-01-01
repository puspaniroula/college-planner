# College Planner

Helps parents compare colleges on what they are likely to cost, not just the sticker price.
Live app: https://puspaniroula.github.io/college-planner/

## Version 1

- Public and private non-profit colleges (2-year and 4-year), by state
- For public colleges outside your state, shows out-of-state tuition instead of net price
- Net price (overall or by family income), in-state and out-of-state tuition
- Graduation rate, biggest majors
- For a chosen major: degrees awarded in a year, by program
- Cost breakdown: tuition, housing, books, other costs, and grants
- Compare up to three colleges side by side, including from different states
- Search by major across all states, 30 colleges at a time
- Pick several states at once; sort by rank
- Students per faculty member on each card
- Questions and answers, including how to look for a college for a given major
- Savings and 529 calculator (federal rules, 2027-28): shows what savings could add per year, as a worst case
- "We live in" can be left blank to see in-state and out-of-state tuition
- Accounting as its own major choice; city and college name suggestions; "Clear all"
- Acceptance rate and number of students on each card; short names such as "Mizzou" work in search
- The graduation sort leaves out colleges under 500 students unless you include them
- A rank by graduation rate among same-length colleges in the state (our own, not an official ranking)
- Works on phone and desktop screens

## Run it

From this folder:

    python3 -m http.server 8000 --bind 127.0.0.1

Then open http://localhost:8000.

## Update the data

    python3 fetch_colleges.py          # all 50 states and D.C., into data/

Get a free key at https://api.data.gov/signup/ and set `SCORECARD_API_KEY` if the shared demo key
is rate-limited (the full download needs it). Never commit the key.

## Limits

- Net price is an average for past students who received federal aid; at public colleges it covers
  in-state students only. It is not an estimate for a particular family.
- No scholarship or financial aid estimates yet.
- Data comes from the U.S. Department of Education's College Scorecard and lags by a year or more.

## No pay figures, on purpose

College Scorecard's pay data is for people who graduated years ago, so showing it could mislead.
The app links to the Bureau of Labor Statistics and Missouri's MERIC instead.

## Disclaimer

For general information and estimates only. Not financial, tax, legal or admissions advice. Data may be out of
date or wrong; confirm with each college. No liability is accepted for decisions based on it, as far as the law
allows. Not affiliated with or endorsed by any college or government agency.

## Privacy

No accounts and no server storing data. Refreshing clears all choices unless you tick "Remember my choices and savings amounts on this device", which keeps them in that browser only.
Do not commit any family's financial details.

## Feedback questions for parents

1. What worried you most about paying for college?
2. What in the app was confusing?
3. What's missing?

## Next

1. Aid estimate from income, savings and 529
2. Scholarship comparison over four years
3. Year-by-year checklist, including Missouri's A+ Scholarship and Bright Flight
