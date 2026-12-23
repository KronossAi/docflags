"""ripgrep option catalog, cross-checked from verified binary and tagged source."""

RG_PRESETS = {
    "ripgrep-15.2.0": {
        "sources": {"rg": ('https://github.com/BurntSushi/ripgrep/releases/download/15.2.0/ripgrep-15.2.0-x86_64-unknown-linux-musl.tar.gz', 'https://github.com/BurntSushi/ripgrep/releases/download/15.2.0/ripgrep-15.2.0-x86_64-unknown-linux-musl.tar.gz.sha256', 'https://github.com/BurntSushi/ripgrep/blob/15.2.0/crates/core/flags/defs.rs')},
        "commands": {
            "rg": """
                A:after-context= auto-hybrid-regex B:before-context= binary block-buffered b:byte-offset
                s:case-sensitive color= colors= column C:context= context-separator= c:count count-matches crlf
                debug dfa-size-limit= E:encoding= engine= field-context-separator= field-match-separator=
                f:file= files l:files-with-matches files-without-match F:fixed-strings L:follow generate=
                g:glob= glob-case-insensitive heading h:help .:hidden hostname-bin= hyperlink-format= iglob=
                ignore i:ignore-case ignore-dot ignore-exclude ignore-file= ignore-file-case-insensitive
                ignore-files ignore-global ignore-messages ignore-parent ignore-vcs include-zero v:invert-match
                json line-buffered n:line-number x:line-regexp M:max-columns= max-columns-preview m:max-count=
                d:max-depth= max-filesize= maxdepth= messages mmap U:multiline multiline-dotall
                no-auto-hybrid-regex no-binary no-block-buffered no-byte-offset no-column no-config
                no-context-separator no-crlf no-encoding I:no-filename no-fixed-strings no-follow
                no-glob-case-insensitive no-heading no-hidden no-ignore no-ignore-dot no-ignore-exclude
                no-ignore-file-case-insensitive no-ignore-files no-ignore-global no-ignore-messages
                no-ignore-parent no-ignore-vcs no-include-zero no-invert-match no-json no-line-buffered
                N:no-line-number no-max-columns-preview no-messages no-mmap no-multiline no-multiline-dotall
                no-one-file-system no-pcre2 no-pcre2-unicode no-pre no-require-git no-search-zip no-sort-files
                no-stats no-text no-trim no-unicode 0:null null-data one-file-system o:only-matching passthrough
                passthru path-separator= P:pcre2 pcre2-unicode pcre2-version pre= pre-glob= p:pretty q:quiet
                regex-size-limit= e:regexp= r:replace= require-git z:search-zip S:smart-case sort= sort-files
                sortr= stats stop-on-nonmatch a:text j:threads= trace trim t:type= type-add= type-clear=
                type-list T:type-not= unicode u:unrestricted V:version vimgrep H:with-filename w:word-regexp
            """,
        },
        "aliases": {"rg": {'--maxdepth': '--max-depth', '--passthrough': '--passthru'}},
    },
}
