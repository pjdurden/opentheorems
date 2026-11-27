# Parking lot

Ideas we will come back to. Not being worked on now.

## Import existing problem collections
Pull problems from other collections and put them in this repo's format
(`Statement.lean` + `meta.toml`, with `Proof.lean` where one already exists):

- **google-deepmind/formal-conjectures**: open conjectures already stated in Lean, tagged by status.
  Mostly a mechanical rewrite into `OpenTheorems.<Slug>.Statement`.
- **Terence Tao's projects**: Equational Theories Project results, and Erdős problems
  (erdosproblems.com) that link to Lean statements.

Before importing:
- Check each source's license and add attribution in `meta.toml` (`source`) and in a NOTICE file.
- Keep their Mathlib version in mind; statements may need porting to ours.
- Imported statements still need faithfulness review, but can cite the upstream review.
- Write an importer script rather than copying by hand, so it can be rerun as upstream grows.
