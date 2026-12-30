SOURCE_DIR := "pages"
BUILD_DIR := "build"
TAGS_DIR := "pages/tags"
LIVE_PORT := "8181"

# List available recipes
default:
    just --list

# Run all steps
all:
    just clean lint build linkcheck size
    just publish-tilde
    just publish

# Clean build and tags directories
clean:
    rm -rf {{BUILD_DIR}} {{TAGS_DIR}}

# Build documentation
build:
    uv run sphinx-build -v --doctree-dir {{BUILD_DIR}}/doctrees {{SOURCE_DIR}} {{BUILD_DIR}}/html

# Download favicons for blogroll links
favicons:
    uv run python -m src.dl_favicons

# Download and dither YouTube/Twitch profile pics for the links page (requires didder)
profile-pics:
    uv run python -m src.dl_profile_pics

# Run linters
lint:
    -prek run --all

# Check for broken links
linkcheck:
    -sphinx-build -b linkcheck {{SOURCE_DIR}} {{BUILD_DIR}}/html

# Serve site with live reloading
live:
    just clean
    uv run sphinx-autobuild {{SOURCE_DIR}} {{BUILD_DIR}}/html \
        --doctree-dir {{BUILD_DIR}}/doctrees \
        --watch assets \
        --watch templates \
        --watch src/conf.py \
        --ignore '*.tmp' \
        --ignore '**/tags/*' \
        --host '0.0.0.0' \
        --port {{LIVE_PORT}} \
        -v

# Publish site to Cloudflare Pages (and login first, if needed)
publish:
    PUBLISH_ENV='prod' just clean build
    wrangler whoami | grep -q 'not authenticated' && wrangler login || echo "✅ Logged in"
    wrangler pages deploy --project-name jwcook {{BUILD_DIR}}/html/

# Publish site to tilde.team
publish-tilde:
    PUBLISH_ENV='dev' just clean build
    rsync -r \
        --perms --times \
        --copy-links \
        --delete \
        --progress \
        {{BUILD_DIR}}/html/* \
        assets/dotfiles/tagline.txt \
        assets/images/avatar.png \
        tilde.team:~/public_html/
    rsync \
        --perms --times \
        assets/dotfiles/.project \
        tilde.team:~/
    ssh tilde.team 'cp ~/public_html/tagline.txt ~/.ring'
    ssh tilde.team 'touch ~/public_html/index.html'

# Get total site size
size:
   /bin/du -h -d 1 {{BUILD_DIR}}/html/ | sort -h
