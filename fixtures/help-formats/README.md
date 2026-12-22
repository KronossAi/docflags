# Help-format regression fixtures

These compact regression fixtures retain representative option-declaration syntax observed in authentic versioned CLI help. Descriptions are abbreviated or synthetic; the full local captures were also tested before reducing the fixtures. Only help and version information were requested, never example commands. The original source projects and their licenses are identified below.

| File | Version | Source / license |
| --- | --- | --- |
| rg-15.2.0.txt | ripgrep 15.2.0 | [source](https://github.com/BurntSushi/ripgrep/tree/15.2.0), MIT or Unlicense |
| uv-pip-install-0.13.15.txt | uv 0.13.15 | [source](https://github.com/astral-sh/uv/tree/0.13.15), Apache-2.0 or MIT |
| uvicorn-0.52.1.txt | uvicorn 0.52.1 | [source](https://github.com/Kludex/uvicorn/tree/0.52.1), BSD-3-Clause |
| python-http-server-3.12.16.txt | CPython 3.12.16 | [source](https://github.com/python/cpython/tree/v3.12.16), PSF |
| ls-9.7.txt | GNU coreutils 9.7 | [source](https://ftp.gnu.org/gnu/coreutils/coreutils-9.7.tar.xz), GPL-3.0-or-later |
| grep-3.11.txt | GNU grep 3.11 | [source](https://ftp.gnu.org/gnu/grep/grep-3.11.tar.xz), GPL-3.0-or-later |

The committed excerpts are deliberately reduced to option syntax and layout. The
plain-text Click fixture also exercises plain Typer-compatible formatting;
the rich Typer box layout and other terminal styling were not tested or
claimed supported.
