# Contributing

For a first change, pick one of the [remaining resident functions](docs/MATCHING.md). Edit its C implementation in `matching/`. The build regenerates its working copies under `build/`, so edits there will be lost.

1. Reproduce the [baseline](README.md#reproduce-the-comparison) before editing.
2. Run the build and audit again after your change. Check the dashboard for regressions, including functions in other units.
3. In your pull request, identify the affected functions, addresses and test results. Report exact matches and behavior checks separately. Disclose AI assistance and describe how you verified the result.
4. Review the staged diff. Include source, tests and notes only. Keep disc images, extracted assets, compiled objects, SDKs, local paths and generated reports out of the repository.

Without the discs, you can run `node tools/test_matching.cjs` from the repository root to test report generation with synthetic inputs.

The current report covers selected functions only. Keep it local. Publishing a whole-game figure will require verified code boundaries, overlay coverage and a reproducible total for the English target.
