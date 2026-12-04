import requests
import os
import base64
import glob

# ===== CONFIGURATION =====
GITHUB_USER = "Yanna0000"        # Your GitHub username
REPO_NAME = "FMS_app_updates"    # Your repository
VERSION_FILE = "version.txt"     # Local version file
TOKEN_FILE = "token.txt"         # File containing GitHub token
DIST_DIR = "dist"                # Build directory
# =========================

def get_token():
    if not os.path.exists(TOKEN_FILE):
        raise FileNotFoundError(f"{TOKEN_FILE} not found! Please create it and add your GitHub token.")
    with open(TOKEN_FILE, "r") as f:
        return f.read().strip()

def get_version():
    with open(VERSION_FILE, "r") as f:
        return f.read().strip()

def find_latest_exe():
    exe_path = os.path.join(DIST_DIR, "FundApp.exe")
    if not os.path.exists(exe_path):
        raise FileNotFoundError("FundApp.exe not found in dist folder.")
    return os.path.basename(exe_path)

def create_or_get_release(version, token):
    url = f"https://api.github.com/repos/{GITHUB_USER}/{REPO_NAME}/releases/tags/v{version}"
    headers = {"Authorization": f"token {token}"}
    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        release = response.json()
        print(f"Release v{version} already exists.")
        return release["upload_url"].split("{")[0], release["id"]

    # Create a new release
    url = f"https://api.github.com/repos/{GITHUB_USER}/{REPO_NAME}/releases"
    data = {
        "tag_name": f"v{version}",
        "name": f"v{version}",
        "body": f"Auto-uploaded release for version {version}.",
        "draft": False,
        "prerelease": False
    }
    response = requests.post(url, json=data, headers=headers)
    response.raise_for_status()
    release = response.json()
    print(f"Created new release: v{version}")
    return release["upload_url"].split("{")[0], release["id"]

def delete_existing_asset(release_id, exe_name, token):
    """Delete existing asset if it already exists in the release."""
    headers = {"Authorization": f"token {token}"}
    url = f"https://api.github.com/repos/{GITHUB_USER}/{REPO_NAME}/releases/{release_id}/assets"
    response = requests.get(url, headers=headers)
    response.raise_for_status()

    assets = response.json()
    for asset in assets:
        if asset["name"] == exe_name:
            asset_id = asset["id"]
            del_url = f"https://api.github.com/repos/{GITHUB_USER}/{REPO_NAME}/releases/assets/{asset_id}"
            del_resp = requests.delete(del_url, headers=headers)
            del_resp.raise_for_status()
            print(f"Deleted old asset: {exe_name}")
            return True
    return False

def upload_asset(upload_url, exe_name, token):
    headers = {
        "Authorization": f"token {token}",
        "Content-Type": "application/octet-stream"
    }
    exe_path = os.path.join(DIST_DIR, exe_name)
    with open(exe_path, "rb") as f:
        url = f"{upload_url}?name={exe_name}"
        response = requests.post(url, headers=headers, data=f)
        response.raise_for_status()
    print(f"Uploaded: {exe_name}")

def update_github_version_file(version, token):
    """Update version.txt in GitHub repository."""
    url = f"https://api.github.com/repos/{GITHUB_USER}/{REPO_NAME}/contents/version.txt"
    headers = {"Authorization": f"token {token}"}
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        sha = response.json()['sha']
    else:
        sha = None  # version.txt doesn't exist yet

    content = base64.b64encode(version.encode('utf-8')).decode('utf-8')

    data = {
        "message": f"Update version.txt to {version}",
        "content": content,
        "sha": sha
    }

    response = requests.put(url, json=data, headers=headers)
    response.raise_for_status()
    print(f"Updated version.txt in GitHub to {version}")

def main():
    token = get_token()
    version = get_version()
    exe_name = find_latest_exe()

    print(f"Uploading {exe_name} as version {version} to GitHub...")
    upload_url, release_id = create_or_get_release(version, token)

    # Delete old asset if needed
    deleted = delete_existing_asset(release_id, exe_name, token)
    if deleted:
        print("Old asset replaced.")

    upload_asset(upload_url, exe_name, token)
    print("Updating version.txt in GitHub...")
    update_github_version_file(version, token)

    print("Upload complete!")

if __name__ == "__main__":
    main()
