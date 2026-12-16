# Binary releases

The explicit [component manifest](components.json) defines the distribution. Historical and research-only images are excluded; tools with distinct active binary contracts remain available. Native host and target are different: only listed hosts can run the packaged tool binaries.

The packer materializes canonical machine images using G0, checks image type and architecture, records the source commit and hashes every packaged file. A deterministic archive is built twice and compared. The native CI must succeed on the exact main revision before publication. Releases require a committed license (including applicable vendored licenses) and an explicit `release/VERSION` matching an alpha tag. Without that file no release is published.

Download the matching archive and SHA256SUMS from Releases; verify the archive and extract it, then verify the files inside:

```sh
sha256sum -c SHA256SUMS --ignore-missing
gh attestation verify <archive.tar.gz> -R luwn-dev/Niron-Genesis
tar -xzf <archive.tar.gz>
sha256sum -c SHA256SUMS
```

Use a new empty extraction directory and keep the downloaded outer checksum file separate from the extracted inner one. GitHub keyless artifact attestations authenticate build provenance; these are not GPG-signed Git tags or Authenticode signatures. The source commit and exact binary contracts are recorded in each archive. Windows users may use 7-Zip or tar and PowerShell Get-FileHash. The release builder is packaging infrastructure; Python is not a native compiler dependency.
