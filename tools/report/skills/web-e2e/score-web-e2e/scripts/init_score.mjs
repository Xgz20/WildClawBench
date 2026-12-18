#!/usr/bin/env node
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { rubricFor, legacy, current } from "./aesthetic_review.mjs";

import { assertManagedScoringOutput, verifyManagedScoringTask } from "./workspace-integrity.mjs";

const DETAILED_PROFILE = "web-e2e-detailed-v1";
const ARTIFACTSBENCH_PROFILE = "artifactsbench-web-v1";
const WEB_3D_PROFILE = "web-3d-modeling-v1";

function parseArgs(argv) {
  const result = {};
  for (let index = 0; index < argv.length; index += 2) {
    const key = argv[index];
    const value = argv[index + 1];
    if (!key?.startsWith("--") || value === undefined) {
      throw new Error(`参数格式错误: ${key ?? ""}`);
    }
    result[key.slice(2)] = value;
  }
  return result;
}

function loadJson(filename) {
  const value = JSON.parse(fs.readFileSync(filename, "utf8"));
  if (!value || Array.isArray(value) || typeof value !== "object") {
    throw new Error(`JSON 顶层必须是对象: ${filename}`);
  }
  return value;
}

function metricProfile(contract) {
  const profile = String(contract.metric_profile ?? DETAILED_PROFILE);
  if (![DETAILED_PROFILE, ARTIFACTSBENCH_PROFILE, WEB_3D_PROFILE].includes(profile)) {
    throw new Error(`不支持的 metric_profile: ${profile}`);
  }
  return profile;
}

export function buildScoreInput(contract) {
  const profile = metricProfile(contract);
  const result = {
    metric_profile: profile,
    evaluation_status: "completed",
    evaluation_error: null,
    site_url: "http://127.0.0.1:4173",
    browser: { name: "", viewport: "" },
    criteria: (contract.criteria ?? []).map((item) => (
      profile === ARTIFACTSBENCH_PROFILE
        ? { key: item.key, raw_score: null, reason: "", actions: [], evidence: [] }
        : { key: item.key, score: null, reason: "", actions: [], evidence: [] }
    )),
    scorer: { agent: "", model: "", session_id: "" },
  };
  if (profile === DETAILED_PROFILE) {
    result.aesthetic = rubricFor(contract) === current ? {
      status: "scored",
      not_scored_reason: null,
      screenshots: [],
      dimensions: current.dimensions.map(({ id }) => ({ id, evidence: [], rationale: "", grade: null })),
      strengths: [],
      defects: [],
    } : {
      status: "completed",
      error: null,
      screenshots: [],
      dimensions: legacy.dimensions.map((item) => ({
        id: item.id,
        score: null,
        rationale: "",
        evidence: [],
      })),
      checklist: legacy.checklist.map((item) => ({
        id: item.id,
        status: null,
        rationale: "",
        evidence: [],
      })),
      strengths: [],
      defects: [],
    };
  }
  return result;
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  if (!args["task-contract"] || !args.output) {
    throw new Error("必须提供 --task-contract 和 --output");
  }
  const output = path.resolve(args.output);
  assertManagedScoringOutput(args["task-contract"], output, "score_input.json");
  verifyManagedScoringTask(args["task-contract"], "init-score");
  if (fs.existsSync(output)) {
    throw new Error(`拒绝覆盖已有评分输入: ${output}`);
  }
  fs.mkdirSync(path.dirname(output), { recursive: true });
  fs.writeFileSync(
    output,
    `${JSON.stringify(buildScoreInput(loadJson(args["task-contract"])), null, 2)}\n`,
    "utf8",
  );
  process.stdout.write(`PASS: ${output}\n`);
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    main();
  } catch (error) {
    process.stderr.write(`FAIL: ${error.message}\n`);
    process.exitCode = 2;
  }
}
