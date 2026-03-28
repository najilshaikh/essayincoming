# Mobile Git Guide - Pushing Commits from Your Phone

This guide explains how to push files you've committed on your phone to GitHub.

## Overview

If you've made commits to this repository using a mobile Git app, you'll need to push those commits to GitHub to sync your changes with the remote repository.

## Prerequisites

- A GitHub account with access to this repository
- A mobile Git client installed on your phone (see options below)
- GitHub authentication configured (Personal Access Token or SSH key)

## Popular Mobile Git Clients

### iOS
- **Working Copy** (Recommended) - Full-featured Git client
- **Git2Go** - Alternative Git client with push capabilities

### Android
- **Termux** - Terminal emulator with Git support
- **MGit** - Git client for Android
- **Pocket Git** - Lightweight Git client

## Step-by-Step Instructions

### Option 1: Using Working Copy (iOS)

1. **Open Working Copy** and navigate to your Podscript repository
2. **Commit your changes** (if not already committed):
   - Tap the repository name
   - Review changed files
   - Tap "Commit" button
   - Enter commit message
   - Tap "Commit" to confirm

3. **Push to GitHub**:
   - Tap the repository name to view repository details
   - Tap the "Push" button (↑ icon) in the toolbar
   - Select the branch you want to push (usually `main` or your feature branch)
   - Tap "Push" to send your commits to GitHub
   - Enter credentials if prompted

### Option 2: Using Termux (Android)

1. **Open Termux** and navigate to your repository:
   ```bash
   cd /path/to/Podscript
   ```

2. **Check your status**:
   ```bash
   git status
   ```

3. **If you haven't committed yet**:
   ```bash
   git add .
   git commit -m "Your commit message"
   ```

4. **Push to GitHub**:
   ```bash
   git push origin main
   ```
   Replace `main` with your branch name if different.

### Option 3: Using MGit (Android)

1. **Open MGit** and select your Podscript repository
2. **Commit changes** (if needed):
   - Tap the repository
   - Tap "Status"
   - Select files to stage
   - Tap "Commit"
   - Enter message and commit

3. **Push to remote**:
   - From repository view, tap menu (⋮)
   - Select "Push"
   - Choose the remote branch
   - Tap "OK" to push

## Authentication Setup

### Using Personal Access Token (HTTPS)

1. **Generate a token on GitHub**:
   - Go to GitHub.com → Settings → Developer settings → Personal access tokens → Tokens (classic)
   - Click "Generate new token (classic)"
   - Give it a name (e.g., "Mobile Git Access")
   - Select scopes: `repo` (full control of private repositories)
   - Click "Generate token"
   - **Copy the token immediately** (you won't see it again)

2. **Configure your mobile Git client**:
   - When prompted for credentials during push
   - Username: Your GitHub username
   - Password: **Use your Personal Access Token** (not your GitHub password)

### Using SSH Keys (Advanced)

1. **Generate SSH key on your phone** (Termux/Working Copy):
   ```bash
   ssh-keygen -t ed25519 -C "your-email@example.com"
   ```

2. **Add SSH key to GitHub**:
   - Copy the public key (`~/.ssh/id_ed25519.pub`)
   - Go to GitHub.com → Settings → SSH and GPG keys
   - Click "New SSH key"
   - Paste your public key
   - Save

3. **Clone/configure repository with SSH URL**:
   ```bash
   git remote set-url origin git@github.com:najilshaikh/Podscript.git
   ```

## Troubleshooting

### "Authentication Failed" Error
- Ensure you're using a Personal Access Token, not your password
- Check that your token has `repo` scope
- Verify token hasn't expired

### "Permission Denied" Error
- Confirm you have push access to the repository
- Check if you're using the correct GitHub username
- For SSH: Verify your SSH key is added to GitHub

### "Updates Were Rejected" Error
- Your local branch is behind the remote
- Pull changes first:
  ```bash
  git pull origin main --rebase
  ```
- Then push again:
  ```bash
  git push origin main
  ```

### "No Commits to Push"
- Your commits are already on GitHub
- Run `git status` to verify
- Check GitHub.com to see if commits appear

## Quick Reference Commands

```bash
# Check repository status
git status

# View commit history
git log --oneline -5

# View remote URL
git remote -v

# Pull latest changes
git pull origin main

# Push commits
git push origin main

# Push to a specific branch
git push origin your-branch-name
```

## Alternative: Using the Batch Script (Desktop Only)

If you're on a Windows desktop, you can use the included `sync_to_github.bat` script:

1. Double-click `sync_to_github.bat`
2. Enter your commit message when prompted
3. The script will automatically add, commit, and push your changes

**Note**: This batch script only works on Windows desktops, not on mobile devices.

## Need Help?

If you continue to have issues pushing from your mobile device:

1. Check your internet connection
2. Verify repository permissions on GitHub
3. Try re-authenticating your Git client
4. Check GitHub status page for service issues
5. Consult your specific Git client's documentation

## Additional Resources

- [GitHub Personal Access Tokens Documentation](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/creating-a-personal-access-token)
- [Working Copy Documentation](https://workingcopyapp.com/manual)
- [Termux Git Wiki](https://wiki.termux.com/wiki/Git)
- [GitHub SSH Setup Guide](https://docs.github.com/en/authentication/connecting-to-github-with-ssh)
