"""The boards' version, and the commit they are built from: each board's back prints them beside its barcode.

VERSION is the boards' own: bump it when ordering boards, or after a significant change to them. The commit is a
KiCad text variable, COMMIT: `make pcbs` has KiBot set it to the commit the boards are built from (`git describe`,
`-dirty` with uncommitted changes, kibot.yaml), and in KiCad the project's own value, UNKNOWN_COMMIT, stands in for it.
"""

VERSION = 1
COMMIT = 'COMMIT'
UNKNOWN_COMMIT = 'unknown'
COMMIT_WIDTH = len('01234567-dirty')  # git describe's short hash, in a tree with changes

# What a board's back prints, and how many characters it takes, its commit expanded
VERSION_TEXT = f'v{VERSION} ${{{COMMIT}}}'
VERSION_LENGTH = len(f'v{VERSION} ') + COMMIT_WIDTH
