# Contributing to SilenceCut

Search the [open issues](https://github.com/DhanushNehru/SilenceRemover/issues)
and [pull requests](https://github.com/DhanushNehru/SilenceRemover/pulls) before
starting. If an issue already describes your idea or bug, use that thread rather
than opening another. For a larger change, discuss the expected behavior before
writing the patch.

## Run and test locally

Follow the [quick start](README.md#quick-start) to set up Flask and make sure
`ffmpeg` and `ffprobe` are on your PATH. From the repository root, with the
virtual environment activated:

```sh
ffmpeg -version
ffprobe -version
python -m pip install pytest
python -m pytest tests/ -v
```

The automated tests check interval handling and upload validation. Some upload
tests mock FFmpeg, so for changes to processing or the browser interface, also
start the app locally with `python app.py` and open <http://localhost:5000>.
Upload a small, non-sensitive MP4 with audible sections separated by a pause.
Check the reported duration and silences, download the result, and play it to
check that the pause was cut without losing audible sections. If you reproduce
a bug using specific threshold, minimum duration, or padding values, record them.

## Open a pull request

Fork the repository and work on a branch. Keep changes focused and add a
regression test for behavior changes where possible. In the pull request,
describe what changed, link the issue, and say which automated or manual
checks you ran. Do not include private videos or generated files from
`uploads/`, `outputs/`, or `temp/`.
