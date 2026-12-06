#!/usr/bin/env node
/**
 * Merges scripts/*-comment-additions.json into subjects/*.json.
 * Assigns sequential comment ids (cN) and preserves replyTo references.
 */
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), "..", "..");

function merge(subjectFile, additionsFile) {
  const db = JSON.parse(fs.readFileSync(path.join(root, "public", subjectFile), "utf8"));
  const additions = JSON.parse(fs.readFileSync(path.join(root, additionsFile), "utf8"));
  let merged = 0;

  for (const post of db.posts) {
    const extra = additions[post.id];
    if (!extra?.length) continue;
    post.comments = post.comments || [];
    let max = 0;
    for (const c of post.comments) {
      const n = parseInt(String(c.id).replace(/^c/, ""), 10);
      if (!Number.isNaN(n)) max = Math.max(max, n);
    }
    for (const c of extra) {
      max += 1;
      post.comments.push({ id: "c" + max, ...c });
      merged += 1;
    }
  }

  fs.writeFileSync(path.join(root, "public", subjectFile), JSON.stringify(db, null, 2) + "\n");
  console.log(`${subjectFile}: +${merged} comments`);
}

merge("subjects/pr.json", "scripts/check/pr-comment-additions.json");
merge("subjects/civpro.json", "scripts/check/civpro-comment-additions.json");