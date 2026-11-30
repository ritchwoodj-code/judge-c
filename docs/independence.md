# Independence

Joseph Ritchwood built Judge-C independently. The project uses only public tools and public-domain or synthetic data. Every claim in the public files traces to this repo, a public tool, or public-domain or synthetic data.

## Controls

Five controls keep private material out of the public repo.

- A banned-term scan checks every public file against a term list that lives only in a private folder.
- The same scan fails any 4-digit number that a private allowlist doesn't clear with a reason.
- A filler scan fails marker words, sample text, empty headings and stub functions.
- A separate review worker reads each unit's diff with read-only tools. The reviewer fails the unit on any confirmed leak of private material.
- Private state lives in a separate folder outside the public repo. No public file copies anything from that folder.

The 3 scanners, the banned-term scan, the 4-digit check and the filler scan, run in the private build system. The public repo holds their outputs only: the files that passed them. It ships none of the scanner code or term lists.
