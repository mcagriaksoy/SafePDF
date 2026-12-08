# WinGet Submission Guide (`mcagriaksoy.SafePDF`)

## 1. Initial Submission (One-Time)
Once `v1.2.0` is published on GitHub Releases (`SafePdf_v1.2.0_iwin64.exe`), run Microsoft's official `wingetcreate` tool on Windows:

```powershell
winget install Microsoft.WingetCreate
wingetcreate new https://github.com/mcagriaksoy/SafePDF/releases/download/v1.2.0/SafePdf_v1.2.0_iwin64.exe
```

Recommended metadata values when prompted:
- **PackageIdentifier:** `mcagriaksoy.SafePDF`
- **PackageName:** `SafePDF`
- **Publisher:** `mcagriaksoy`
- **License:** `GPL-3.0`
- **PackageUrl:** `https://safepdf.de`
- **ShortDescription:** `Open-source, 100% offline PDF toolkit for compressing, splitting, merging, converting, encrypting, and repairing PDFs locally.`
- **SilentSwitch:** `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART`

`wingetcreate` will fork `microsoft/winget-pkgs` and open the initial PR automatically.

## 2. Automatic Updates on Future Releases
`.github/workflows/release.yml` already includes a `winget` job (`vedantmgoyal9/winget-releaser`).
Add a GitHub Personal Access Token (`public_repo` scope) as repository secret **`WINGET_GITHUB_TOKEN`**, and every future `v*` tag release will automatically open a WinGet update PR.
