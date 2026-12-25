// Only for the 21 December Windows aggregate. No images or private files.
'use strict'

function partition(data) {
  const output = []
  for (const [cohort, sizes] of [['muct', [47, 50, 97]], ['pics_2d_colour', [23, 50, 77]]]) {
    for (const [index, gallery] of sizes.entries()) {
      const split = index === 0 ? 'calibration' : 'validation'
      for (const arm of ['candidate_090', 'exploratory_080']) {
        const key = `${split}-${gallery}-${arm}`
        const row = data[cohort].runs[key]
        function check(ok, field) {
          if (!ok) throw new Error(`${cohort}/${key} inconsistent ${field}`)
        }
        check(row.split === split && row.configuration === arm, 'run')
        const t = row.total
        const [guard, plain, primary] = ['evaluator', 'possible_without_guard', 'check_primary'].map(name => {
          const { thresholds: p, counts: c, fpir, fnir } = row[name]
          check(p.possible === (name === 'check_primary' ? .52 : .47) && p.likely === .52 &&
            p.strong === .57 && p.margin === (name === 'evaluator' ? .21 : 0), 'thresholds')
          check(Object.values(c).every(n => Number.isSafeInteger(n) && n >= 0), 'counts')
          check(c.known === t.known && c.unknown === t.unknown && c.wrong_known === 0, 'population')
          check(c.review === c.correct + fpir.errors + c.ambiguous &&
            c.unknown_suggested === fpir.errors + (c.unknown_defer ?? 0) &&
            c.ambiguous === (c.known_defer ?? 0) + (c.unknown_defer ?? 0) &&
            fnir.errors === c.known - c.correct, 'dispositions')
          return c
        })
        check(t.check_primary === primary.review && t.check_correct === primary.correct &&
          !plain.ambiguous && !primary.ambiguous && guard.review === plain.review, 'review')
        const scored = t.detected
        const weak = scored - plain.review
        const possible = plain.review - primary.review
        const weakKnown = plain.known_reject ?? 0
        const weakUnknown = plain.unknown_reject ?? 0
        check(scored === t.known + t.unknown - (plain.known_unscored ?? 0) - (plain.unknown_unscored ?? 0)
          && weak === weakKnown + weakUnknown && possible === (plain.possible ?? 0), 'score bands')
        const deferredPossible = possible - (guard.possible ?? 0)
        const deferredPrimary = guard.ambiguous - deferredPossible
        check(deferredPossible >= 0 && deferredPrimary >= 0 && deferredPrimary <= primary.review, 'guard')
        const weakRankOne = t.rank1 - plain.correct
        check(t.rank1 === t.rank5 && weakRankOne >= 0 && weakRankOne <= weakKnown, 'rank')
        output.push({ cohort, key, scored, primary: primary.review, possible,
          weakKnown, weakRankOne, weakUnknown, deferredPossible, deferredPrimary })
      }
    }
  }
  return output
}

function controls(data) {
  const cases = [
    r => r.evaluator.thresholds.margin = 0,
    r => r.total.detected++,
    r => r.total.rank5--,
    r => r.possible_without_guard.counts.known_reject++,
    r => r.evaluator.fpir.errors++,
    r => r.check_primary.counts.review++,
    r => r.evaluator.counts.possible = 8
  ]
  for (const change of cases) {
    const altered = JSON.parse(JSON.stringify(data))
    change(altered.pics_2d_colour.runs['validation-77-candidate_090'])
    let rejected = false
    try { partition(altered) } catch (error) {
      if (!error.message.includes('inconsistent')) throw error
      rejected = true
    }
    if (!rejected) throw new Error('Altered row passed')
  }
  return cases.length
}

const bytes = require('node:fs').readFileSync(process.argv[2])
const digest = require('node:crypto').createHash('sha256').update(bytes).digest('hex')
if (![
  '7db74da51aa60b1d3f99fc806b4317d25e4569587bdad8a98d2e006c2a2c99fb',
  'a3cf999b3a23b4f9d675c637409d9d88b4f76c5c622c98990a9420d696fb495e'
].includes(digest)) throw new Error('Expected the pinned Windows summary (LF or CRLF)')
const data = JSON.parse(bytes.toString('utf8'))
const rows = partition(data)
console.log(JSON.stringify({ rejectedControls: controls(data), rows }, null, 2))
