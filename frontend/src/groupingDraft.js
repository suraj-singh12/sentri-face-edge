export function groupingDetailPlan(buckets, reviews, choices = {}) {
  const memberships = reviews.map(review => ({ review, ids: new Set(review.media.map(item => item.media_id)) }));
  const same = (ids, bucket) => ids.size === bucket.length && bucket.every(item => ids.has(item.media_id));
  const exact = buckets.map(bucket => memberships.find(entry => same(entry.ids, bucket))?.review);
  const used = new Set(exact.filter(Boolean).map(review => review.review_id));
  return buckets.map((bucket, index) => {
    const key = bucket.map(item => item.media_id).sort().join(",");
    const candidates = memberships.filter(entry => bucket.some(item => entry.ids.has(item.media_id)));
    if (exact[index]) return { key, source: exact[index].review_id, exact: true, candidates: [exact[index]] };
    const available = candidates.map(entry => entry.review).filter(review => !used.has(review.review_id));
    const entered = available.filter(review => Object.keys(review.event_details || {}).length);
    const defaultSource = entered.length > 1 ? "" : (entered[0] || available[0])?.review_id || "new";
    const source = choices[key] ?? defaultSource;
    if (source && source !== "new") used.add(source);
    return { key, source, exact: false, candidates: candidates.map(entry => entry.review) };
  });
}
