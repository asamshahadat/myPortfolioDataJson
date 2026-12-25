# myPortfolioDataJson

Single source of truth for S M Shahadat Hossain's portfolio projects. Any site
(React, plain HTML, PHP, WordPress…) can fetch this JSON and display it.
Update `portfolio.json`, push, and every site picks up the change — no rebuild.

## URL

```
https://asamshahadat.github.io/myPortfolioDataJson/portfolio.json
```

Images live in `images/<project-folder>/` and are referenced by full URL inside
the JSON, so they work from any domain.

## Fields

| Field          | Type     | Notes                                              |
| -------------- | -------- | -------------------------------------------------- |
| `id`           | number   | Unique; higher = newer                             |
| `images`       | string[] | Full image URLs; first one is the cover            |
| `title`        | string   |                                                    |
| `description`  | string   |                                                    |
| `category`     | string   | `wordpress` or `frontend`                          |
| `industry`     | string   | Optional; primary industry                         |
| `industries`   | string[] | Optional; every industry the project belongs to. Filter with `p.industries \|\| [p.industry]` |
| `project_type` | string   |                                                    |
| `link`         | string   | Live URL; may be empty                             |

Adding new fields is safe. Renaming or removing fields breaks sites that use them.

## Adding a project

1. Put screenshots in `images/<project-folder>/1.png`, `2.png`, …
2. Add an entry at the top of `portfolio.json` with the next `id` and full URLs:
   `https://asamshahadat.github.io/myPortfolioDataJson/images/<project-folder>/1.png`
3. Commit and push.

## Thumbnails

Every project has a small card image (640 px wide, WebP) next to its first
screenshot:

| First image           | Thumbnail                   |
| --------------------- | --------------------------- |
| `images/jma/1.png`    | `images/jma/thumb.webp`     |
| `images/potolia.png`  | `images/potolia-thumb.webp` |

Images that sit directly in `images/` share that folder, so their thumbnail
carries the image name. Get the thumbnail URL from the first image like this:

```js
const thumb = url => /\/images\/[^/]+$/.test(url)
  ? url.replace(/\.\w+$/, '-thumb.webp')
  : url.replace(/[^/]+$/, 'thumb.webp');
```

You do not have to make them yourself. When `portfolio.json` or an image changes
on `main`, the **Thumbnails** GitHub Action makes the missing ones, commits them
and waits until they are public. Run `git pull` before your next push, because
the Action may have added a commit.

To make them on your computer:

```
pip install -r helper/requirements.txt
python helper/make_thumbs.py
```

Add `--force` to remake all of them.

## Rebuild the website automatically

The Action can tell your website to rebuild as its last step. For this it needs
a secret named `SITE_DEPLOY_HOOK`. Without it, the step is skipped.

1. In your website's hosting dashboard, create a **deploy hook** (some hosts
   call it a build hook) and copy its URL.
2. Open this repo on GitHub and go to **Settings**.
3. In the left menu, open **Secrets and variables**, then **Actions**.
4. Click **New repository secret**.
5. Name: `SITE_DEPLOY_HOOK`. Secret: paste the URL. Click **Add secret**.
6. To test it, open the **Actions** tab, choose **Thumbnails**, then
   **Run workflow**. The step "Rebuild the website" should say
   "Website rebuild requested."

Keep the URL private. Anyone who has it can start a rebuild.

## Usage

### HTML / JavaScript

```html
<div id="projects"></div>
<script>
  fetch('https://asamshahadat.github.io/myPortfolioDataJson/portfolio.json')
    .then(res => res.json())
    .then(projects => {
      document.getElementById('projects').innerHTML = projects.map(p => `
        <div class="card">
          <img src="${p.images[0]}" alt="${p.title}">
          <h3>${p.title}</h3>
          <p>${p.description}</p>
        </div>
      `).join('');
    });
</script>
```

### PHP

```php
<?php
$projects = json_decode(
    file_get_contents('https://asamshahadat.github.io/myPortfolioDataJson/portfolio.json'),
    true
);
foreach ($projects as $p) {
    echo '<h3>' . htmlspecialchars($p['title']) . '</h3>';
}
```
