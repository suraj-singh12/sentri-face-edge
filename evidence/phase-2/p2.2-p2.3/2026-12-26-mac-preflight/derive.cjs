// Reproduce the condition bounds from the pinned, anonymous Windows aggregate only.
"use strict"
const { readFileSync } = require("node:fs")
const { createHash } = require("node:crypto")

function analyze(summary) {
  const check = (ok, what) => { if (!ok) throw new Error(what) }
  const out = {}
  for (const arm of ["candidate_090", "exploratory_080"]) {
    for (const size of [50, 77]) {
      const key = "validation-" + size + "-" + arm
      const run = summary.pics_2d_colour.runs[key]
      const t = run.total, q = run.possible_without_guard.counts
      const {possible, likely, strong, margin} = run.evaluator.thresholds
      check(possible === .47 && likely === .52 && strong === .57 && margin === .21, "policy drift")
      check(run.possible_without_guard.thresholds.possible === possible &&
            run.possible_without_guard.thresholds.margin === 0, "guard-off policy")
      check(!t.wrong_known && !q.wrong_known && t.rank1 === t.rank5 &&
            t.known_unscored === t.known_missed && !t.known_input_error, "rank or coverage assumptions")
      check(q.correct === t.correct + t.known_defer && q.known_reject === t.known_reject,
            "all known deferrals must be correct without the guard")
      const below = t.rank1 - q.correct
      const outside = t.known - t.known_missed - t.rank5
      // Every retrieved rank-one rejection consumes at least one low genuine pair.
      // Any remaining enrolled search outside the top five also consumes at least one.
      const cap = Math.min(outside, run.pairs.fnmr_errors - below)
      check(below >= 0 && cap >= 0 && outside + below === t.known_reject, "pair budget")
      const byCondition = {}
      let sumOutside = 0, sumBelow = 0, sumMissed = 0, sumCorrect = 0, sumKnown = 0
      for (const [name, c] of Object.entries(run.conditions)) {
        const off = run.policies_by_condition[name].possible_without_guard.counts
        const missed = c.known_missed || 0
        const residual = c.known - missed - c.rank5
        const rejected = c.rank1 - off.correct
        check(c.rank1 === c.rank5 && off.correct === c.correct + (c.known_defer || 0) &&
              !off.wrong_known && rejected >= 0 && residual >= 0, name)
        check(residual + rejected === (c.known_reject || 0), "condition reconciliation")
        byCondition[name] = {
          known: c.known, correct: c.correct, missedLabel: missed, belowAtRank1: rejected,
          deferred: c.known_defer || 0, outsideTop5: residual,
          detectedWithoutReference: [Math.max(0, residual - cap), residual]
        }
        sumOutside += residual
        sumBelow += rejected
        sumMissed += missed
        sumCorrect += c.correct
        sumKnown += c.known
      }
      check(sumOutside === outside && sumBelow === below && sumMissed === t.known_missed &&
            sumCorrect === t.correct && sumKnown === t.known, "condition totals")
      const e = run.enrollment
      check(e.attempted === e.confirmed + e.quality_failed + (e.localization_failed || 0), "references")
      if (size === 50) check(e.quality_failed === e.references_failed, "G50 quality-only failures")
      out[key] = {known: t.known, correct: t.correct, missedLabel: t.known_missed,
        belowAtRank1: below, deferred: t.known_defer, outsideTop5: outside,
        enrolledOutsideTop5: [0, cap], detectedWithoutReference: [outside - cap, outside],
        byCondition}
    }
  }
  check(new Set(Object.values(out).map(row => JSON.stringify(row))).size === 1, "arms or sizes differ")
  return out
}

const raw = readFileSync(process.argv[2], "utf8").replace(/\r\n/g, "\n")
if (createHash("sha256").update(raw).digest("hex") !== "7db74da51aa60b1d3f99fc806b4317d25e4569587bdad8a98d2e006c2a2c99fb") {
  throw new Error("Expected the 21 December consolidated Windows summary (normalized to LF)")
}
console.log(JSON.stringify(analyze(JSON.parse(raw)), null, 2))
