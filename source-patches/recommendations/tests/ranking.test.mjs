import assert from "node:assert/strict";
import { rankCandidates } from "../workers/newstally-api/recommendations.js";

const now = Date.now();
function article(fid, category, title, extra = {}) {
  return {
    fid,
    collection: "author_posts",
    title,
    category,
    summary: "A verified NewsTally Desk summary with useful context for readers.",
    description: "A verified NewsTally Desk summary with useful context for readers.",
    image: "https://newstally.in/assets/news.jpg",
    url: "https://newstally.in/en/news/" + fid,
    published_at_ms: now - 60 * 60 * 1000,
    saved_at_ms: now - 60 * 60 * 1000,
    is_breaking: 0,
    breaking_until_ms: null,
    trending_priority: 0,
    hashtags: "[]",
    seo_keywords: "[]",
    ...extra,
  };
}

const rows = [
  article("cricket-1", "Cricket", "India cricket team announces squad for next ODI series"),
  article("cricket-2", "Cricket", "India wins close ODI series after strong batting display"),
  article("tech-1", "Technology", "Technology companies expand AI safety research in India"),
  article("tech-2", "Technology", "New smartphone software update adds security controls"),
  article("business-1", "Business", "Indian banks report stronger quarterly deposit growth"),
  article("world-1", "World", "International climate talks reach a new agreement"),
  article("national-1", "National", "Government announces new public infrastructure programme"),
  article("sports-1", "Sports", "Indian athlete wins international championship medal"),
  article("bcci-1", "Cricket", "BCCI reviews national cricket selection policy", {
    hashtags: '["BCCI","IndiaCricket"]',
  }),
  article("breaking-1", "National", "Major public safety update issued for affected districts", {
    is_breaking: 1,
    breaking_until_ms: now + 60 * 60 * 1000,
  }),
];

const forYouInterest = [
  { interest_type: "category", interest_key: "cricket", score: 100, is_explicit: 1, last_event_ms: now },
];
const ntQuickInterest = [
  { interest_type: "category", interest_key: "technology", score: 100, is_explicit: 1, last_event_ms: now },
];

const forYou = rankCandidates(rows, forYouInterest, new Set(), "FOR_YOU", now);
const ntQuick = rankCandidates(rows, ntQuickInterest, new Set(), "NTQUICK", now);
const regularForYou = forYou.filter((entry) => !entry.item.isBreaking);
assert.equal(regularForYou[0].item.category, "Cricket", "For You must prioritise explicit cricket interest after protected breaking news");
const regularNtQuick = ntQuick.filter((entry) => !entry.item.isBreaking);
assert.equal(regularNtQuick[0].item.category, "Technology", "NTquick must use its own technology profile after protected breaking news");
assert.notEqual(regularForYou[0].item.id, regularNtQuick[0].item.id, "The two surfaces must be able to rank differently after protected breaking news");

const bcciProfile = [
  { interest_type: "entity", interest_key: "bcci", score: 100, is_explicit: 1, last_event_ms: now },
];
const entityRanked = rankCandidates(rows, bcciProfile, new Set(), "FOR_YOU", now);
const regularEntityRanked = entityRanked.filter((entry) => !entry.item.isBreaking);
assert.equal(regularEntityRanked[0].item.id, "bcci-1", "An explicit entity interest must influence ranking after protected breaking news");

const coldStart = rankCandidates(rows, [], new Set(), "FOR_YOU", now);
assert.ok(coldStart.length > 0, "Cold start must use real candidate rows");
assert.ok(coldStart.every((entry) => entry.item.id && entry.item.title), "Cold start must not create dummy articles");

const breakingRanked = rankCandidates(rows, [], new Set(), "FOR_YOU", now);
assert.equal(breakingRanked[0].item.id, "breaking-1", "Active editorial breaking flag must receive importance priority");

const duplicateRows = [
  article("dup-1", "Business", "Same RBI policy headline repeated in NewsTally"),
  article("dup-2", "Business", "Same RBI policy headline repeated in NewsTally"),
  article("different-1", "World", "Different international development"),
];
const deduped = rankCandidates(duplicateRows, [], new Set(), "FOR_YOU", now);
assert.equal(deduped.length, 2, "Exact duplicate headlines should be reduced");

const diversityRows = [
  ...Array.from({ length: 8 }, (_, i) => article("national-" + i, "National", "National infrastructure update " + i)),
  ...Array.from({ length: 4 }, (_, i) => article("sports-" + i, "Sports", "Sports event update " + i)),
  ...Array.from({ length: 4 }, (_, i) => article("world-" + i, "World", "International event update " + i)),
];
const diversified = rankCandidates(diversityRows, [], new Set(), "FOR_YOU", now);
const topFive = diversified.slice(0, 5);
const nationalCount = topFive.filter((entry) => entry.item.category === "National").length;
assert.ok(nationalCount <= 3, "Category concentration should be limited when other categories exist");
assert.ok(topFive.some((entry) => entry.item.category === "Sports" || entry.item.category === "World"),
  "Available alternative categories should receive discovery slots");

console.log("Recommendation ranking tests passed:");
console.log("- independent For You / NTquick rankings");
console.log("- entity interest ranking");
console.log("- cold-start real content only");
console.log("- active breaking-news importance");
console.log("- exact headline deduplication");
console.log("- category diversity concentration control");
