#!/usr/bin/env node
import fs from "node:fs";
import { createHash } from "node:crypto";
import { detectImageFormat } from "./screenshot_receiver.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";

function reference(name) {
  return fs.readFileSync(new URL(`../references/${name}`, import.meta.url), "utf8");
}

export const current = JSON.parse(reference("aesthetic-rubric.json"));
export const legacy = JSON.parse(reference("aesthetic-rubric-v1.json"));

// Only a frozen contract can select the historical checklist. Never infer it from an Agent answer.
export function rubricFor(contract) {
  const { rubric_id: id, rubric_version: version } = contract.aesthetic_metric ?? {};
  if (id == null && version == null) return current;
  const rubric = [current, legacy].find(item => item.rubric_id === id);
  if (!rubric || (version != null && version !== rubric.rubric_version)) {
    throw new Error(`不支持的美观度标准: ${id} / ${version}`);
  }
  return rubric;
}

function required(value, name) {
  if (typeof value !== "string" || !value.trim()) throw new Error(`${name} 不能为空`);
  return value.trim();
}

// Compare actual pixels with the receipt. Codex Browser can return a native JPEG.
function imageSize(bytes, name) {
  const format = detectImageFormat(bytes);
  if (format === "png" && /\.png$/i.test(name) && bytes.length >= 24 && bytes.toString("ascii", 12, 16) === "IHDR") {
    return { width: bytes.readUInt32BE(16), height: bytes.readUInt32BE(20) };
  }
  if (format === "jpeg" && /\.jpe?g$/i.test(name)) {
    // Skip APP/EXIF and quantization tables up to the Start Of Frame marker.
    let pos = 2;
    while (pos + 8 < bytes.length && bytes[pos] === 0xff) {
      while (bytes[pos] === 0xff) pos++;
      const marker = bytes[pos++];
      if (marker === 0xda || marker === 0xd9 || pos + 2 > bytes.length) break;
      const size = bytes.readUInt16BE(pos);
      if (size < 2 || pos + size > bytes.length) break;
      if (size >= 8 && [0xc0, 0xc1, 0xc2].includes(marker)) {
        return { width: bytes.readUInt16BE(pos + 5), height: bytes.readUInt16BE(pos + 3) };
      }
      pos += size;
    }
  }
  throw new Error("无法核验美观度截图格式和尺寸: " + name);
}

export function verifyReviewImages(privateDir, screenshots) {
  const seen = new Set();
  const evidence = path.join(privateDir, "evidence");
  if (fs.lstatSync(evidence).isSymbolicLink()) throw new Error("美观度证据目录不能是符号链接");
  for (const image of screenshots) {
    const target = path.join(privateDir, image.path);
    const stat = fs.lstatSync(target);
    if (!stat.isFile() || stat.size > 100 * 1024 * 1024 || path.dirname(target) !== evidence) {
      throw new Error("美观度截图文件无效: " + image.label);
    }
    const bytes = fs.readFileSync(target);
    const { width, height } = imageSize(bytes, image.path);
    if (image.viewport.width !== width || image.viewport.height !== height) {
      throw new Error("美观度截图尺寸与文件不符: " + image.label + " 实际 " + width + "×" + height);
    }
    const sha = createHash("sha256").update(bytes).digest("hex");
    if (seen.has(sha)) throw new Error("美观度截图内容重复: " + image.label);
    seen.add(sha);
  }
}

function reviewSet(screenshots) {
  if (!Array.isArray(screenshots)) throw new Error("aesthetic.screenshots 必须是数组");
  const names = new Set();
  const labels = new Set();
  const desktopStates = new Set();
  let narrow = false;
  const images = screenshots.map((image, index) => {
    const key = `aesthetic.screenshots[${index}]`;
    const label = required(image?.label, key + ".label");
    const name = required(image.path, key + ".path").replace(/^evidence\//, "");
    if (image.path !== "evidence/" + name || !/^[\w-][\w.-]*\.(?:png|jpe?g)$/i.test(name)
        || !/^[\p{L}\p{N}_-][\p{L}\p{N}_.-]*$/u.test(label)
        || /astudio|astronstudio|chatgpt|codex|workbuddy|deepseek|spark|gpt-?\d|claude|gemini|agent[-_]?cube/i.test(label + " " + name)) {
      throw new Error(`${key} 请使用匿名截图标识和 evidence/ 下的匿名视口图文件名`);
    }
    if (names.has(name.toLowerCase()) || labels.has(label)) throw new Error(`${key} 截图文件或标识重复`);
    names.add(name.toLowerCase());
    labels.add(label);
    const { width, height } = image.viewport ?? {};
    if (![width, height].every(n => Number.isInteger(n) && n > 0 && n <= 10000) || image.fullPage === true) {
      throw new Error(`${key} 必须标注实际视口尺寸，不接受整页截图`);
    }
    const state = required(image.state, key + ".state");
    if (width >= 1024) desktopStates.add(state);
    if (width <= 480) narrow = true;
    return { label, path: image.path, viewport: { width, height }, state, description: required(image.description, key + ".description") };
  });
  const reason = desktopStates.size < 2 || !narrow
    ? "取证不足，需至少两张不同状态的桌面视口图（宽 ≥1024px，首屏与主体或交互态）和一张窄屏图（宽 ≤480px）"
    : null;
  return { images, labels, reason };
}

export function reviewPrompt(contract, screenshots, privateDir) {
  if ((contract.metric_profile ?? "web-e2e-detailed-v1") !== "web-e2e-detailed-v1" || rubricFor(contract) !== current) {
    throw new Error("仅新版常规 Web 使用六维评审 Prompt");
  }
  const { images, reason } = reviewSet(screenshots);
  if (reason) return JSON.stringify({status: "not_scored", not_scored_reason: reason, dimensions: [], strengths: [], defects: []});
  if (privateDir) verifyReviewImages(privateDir, images);
  required(contract.prompt, "task_contract.prompt");
  const list = images.map(image => "- " + image.label).join("\n");
  // Replacements are literal. Do not expand $-sequences or rescan untrusted task text.
  return reference("aesthetic-review-prompt.txt")
    .replace("${screenshots}", () => list)
    .replace("${prompt}", () => contract.prompt);
}

export function finalizeReview(raw, evaluationError) {
  const { rubric_id, rubric_version, scoring_mode, included_in_total, max_score } = current;
  const base = { rubric_id, rubric_version, scoring_mode, included_in_total, max_score };
  function absent(status, reason, screenshots = []) {
    const fields = status === "not_scored" ? { not_scored_reason: reason } : { error: reason };
    return {
      evaluation: { status, ...fields, screenshots, dimensions: [], strengths: [], defects: [] },
      metrics: { ...base, status, reason, score: null, primary_dimensions: {}, grades: {}, hard_issues: [] },
    };
  }
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) throw new Error("缺少新版美观度评审 aesthetic");
  if (raw.score != null || raw.checklist != null || raw.aesthetic_score != null
      || (Array.isArray(raw.dimensions) && raw.dimensions.some(item => item?.score != null))) {
    throw new Error("新版美观度只填写档位，不接受手填分数或旧检查点");
  }
  if (raw.status === "evaluation_error") return absent(raw.status, required(raw.error, "aesthetic.error"));
  if (raw.status !== "scored" && raw.status !== "not_scored") throw new Error("非法 aesthetic.status");
  if (evaluationError && !raw.screenshots?.length && raw.status === "scored") {
    return absent("evaluation_error", evaluationError);
  }
  const { images, labels, reason } = reviewSet(raw.screenshots ?? []);
  if (raw.status === "not_scored") {
    if (!Array.isArray(raw.dimensions) || raw.dimensions.length) throw new Error("not_scored 的 dimensions 必须为 []");
    return absent(raw.status, required(raw.not_scored_reason, "aesthetic.not_scored_reason"), images);
  }
  if (reason) return absent("not_scored", reason, images);
  if (raw.not_scored_reason != null || raw.error != null) throw new Error("scored 不允许附带异常或未评分原因");
  if (!Array.isArray(raw.dimensions) || raw.dimensions.length !== current.dimensions.length) {
    throw new Error("美观度必须按顺序填写 A-1 至 A-6");
  }
  const dimensions = current.dimensions.map(({ id, name, weight, allow_na }, i) => {
    const item = raw.dimensions[i];
    if (item?.id !== id) throw new Error(`美观度维度顺序错误，期望 ${id}`);
    const { evidence, grade } = item;
    if (!Array.isArray(evidence) || !evidence.length || evidence.some(label => !labels.has(label))) {
      throw new Error(`${id} 必须引用本次评审截图标识`);
    }
    const rationale = required(item.rationale, id + ".rationale");
    if (typeof grade !== "string" || !(Object.hasOwn(current.grade_values, grade) || (allow_na && grade === "NA"))) {
      throw new Error(`${id} 档位非法，仅 A-3 在页面几乎无文字时允许 NA`);
    }
    return { id, name, weight, evidence, rationale, grade, score: current.grade_values[grade] ?? null };
  });
  if (!Array.isArray(raw.strengths) || !Array.isArray(raw.defects)) throw new Error("strengths 和 defects 必须是数组");
  const strengths = raw.strengths.map(value => {
    const text = required(value, "strengths");
    if (!images.some(image => text.includes(image.label))) throw new Error("strengths 必须注明截图标识");
    return text;
  });
  const grades = Object.fromEntries(dimensions.map(d => [d.id, d.grade]));
  const defects = raw.defects.map(item => {
    const { dim, severity, where } = item ?? {};
    if (typeof dim !== "string" || !Object.hasOwn(grades, dim) || grades[dim] === "NA" || !current.defect_severities.includes(severity)
        || !labels.has(where) || (severity === "hard" && grades[dim] !== "差")) {
      throw new Error("缺陷必须关联有效维度和截图，hard 硬伤对应维度必须评为差");
    }
    return { dim, severity, where, description: required(item.description, "defects.description") };
  });
  const hardIssues = defects.filter(item => item.severity === "hard");
  for (const d of dimensions) {
    if (d.grade === "差" && !hardIssues.some(item => item.dim === d.id)) {
      hardIssues.push({ dim: d.id, where: d.evidence.join("、"), description: d.rationale });
    }
  }
  const active = dimensions.filter(d => d.score !== null);
  const weight = active.reduce((sum, d) => sum + d.weight, 0);
  const points = active.reduce((sum, d) => sum + d.score * d.weight, 0);
  return {
    evaluation: { status: "scored", not_scored_reason: null, screenshots: images, dimensions, strengths, defects },
    metrics: {
      ...base, status: "scored", score: Math.round(points * 10 / weight) / 10,
      primary_dimensions: Object.fromEntries(dimensions.map(d => [d.id, d.score])),
      grades, hard_issues: hardIssues,
    },
  };
}

if (process.argv[1] && fs.realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const read = name => JSON.parse(fs.readFileSync(path.join("private-scoring", name), "utf8"));
    process.stdout.write(reviewPrompt(read("task_contract.json"), read("score_input.json").aesthetic.screenshots, "private-scoring"));
  } catch (error) {
    process.stderr.write(`FAIL: ${error.message}\n`);
    process.exitCode = 2;
  }
}
