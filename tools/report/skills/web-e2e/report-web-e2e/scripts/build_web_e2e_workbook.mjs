#!/usr/bin/env node
import fs from "node:fs/promises";
import path from "node:path";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";
import { scoreOrder, metricDisplay, tokenComparison, timingComparison, TOKEN_HEADERS, TIMING_HEADERS } from './report-presentation.mjs';


function argsFrom(argv) {
  const args = {};
  for (let index = 0; index < argv.length; index += 2) {
    const key = argv[index];
    if (!key?.startsWith("--") || argv[index + 1] === undefined) {
      throw new Error(`非法参数: ${key ?? ""}`);
    }
    args[key.slice(2)] = argv[index + 1];
  }
  for (const key of ["input", "output", "preview-dir"]) {
    if (!args[key]) throw new Error(`缺少 --${key}`);
  }
  return args;
}


function columnName(number) {
  let value = number;
  let result = "";
  while (value > 0) {
    value -= 1;
    result = String.fromCharCode(65 + (value % 26)) + result;
    value = Math.floor(value / 26);
  }
  return result;
}


function shown(value) {
  return value === null || value === undefined ? "-" : value;
}


const COLORS = {
  navy: "#16324F",
  blue: "#2F75B5",
  lightBlue: "#D9EAF7",
  pale: "#F4F7FA",
  white: "#FFFFFF",
  text: "#1F2937",
  border: "#D8DEE8",
  amber: "#FFF2CC",
};
const GROUP_COLORS = {
  content_structure: "#2F75B5",
  interaction_function: "#548235",
  visual_layout: "#8064A2",
  render_integrity: "#2F75B5",
  layout_hierarchy: "#548235",
  color_typography: "#C55A11",
  component_state: "#8064A2",
  responsive: "#008C95",
  tone_fit: "#A64D79",
  other: "#6B7280",
};
const ARTIFACTSBENCH_PROFILE = "artifactsbench-web-v1";
const WEB_3D_PROFILE = "web-3d-modeling-v1";

function collectionNote(collection) {
  if (!collection?.metrics) return "legacy（未记录采集来源状态）";
  const states = {};
  for (const { status } of Object.values(collection.metrics)) states[status] = (states[status] || 0) + 1;
  return [Object.entries(states).map(([k, v]) => `${k}:${v}`).join("; "), ...(collection.warnings || [])].join("\n");
}

// 覆盖情况集中放在效率对比的耗时表之后，不增新 Sheet。
function writeResourceCoverage(sheet, row, units) {
  styleSection(sheet, row, 8, "资源数据覆盖（输入含缓存；请求非HTTP尝试；后台/未关联子任务除外）");
  const rows = units.flatMap(unit => Object.values(unit.resource_metrics || {}).map(m => [
    unit.unit, m.label, m.total, m.known_subtotal, `${m.covered_cases}/${m.total_cases}`, m.partial_cases, m.inferred_cases,
    Object.entries(m.status_counts || {}).map(([k, v]) => `${k}:${v}`).join("; "),
  ]));
  const end = writeTable(sheet, row + 1, ["模型@Harness", "指标", "完整总量", "已知小计", "完整覆盖", "部分记录数", "推导记录数", "来源状态"], rows);
  if (rows.length) {
    sheet.getRange(`A${row + 2}:H${end}`).format.wrapText = true;
    sheet.getRange(`A${row + 2}:H${end}`).format.rowHeight = 42;
    for (let i = 0; i < rows.length; i += 1) {
      sheet.getRange(`C${row + 2 + i}:D${row + 2 + i}`).format.numberFormat = rows[i][1].includes("耗时") ? "#,##0.000" : "#,##0";
    }
    sheet.getRange(`E${row + 2}:G${end}`).format.horizontalAlignment = "center";
    sheet.getRange(`F${row + 2}:G${end}`).format.numberFormat = "0";
  }
  return end;
}

function subtotalNote(sheet, row, columns, includeTaskTiming = false) {
  sheet.mergeCells(`A${row}:${columnName(columns)}${row}`);
  const note = includeTaskTiming
    ? '浅黄色数值为已知小计或基于小计计算的指标，完整总量仍未知；平均 Token 和平均任务耗时使用冻结用例数作分母。任务耗时来自原生 agent_duration_seconds；P50/P90仅在逐题计时完整覆盖时按线性插值计算，流程耗时不作替代。覆盖和来源状态见下方。'
    : '浅黄色数值为已知小计或基于小计计算的指标，完整总量仍未知；完整覆盖和来源状态见效率对比下方。平均 Token 使用冻结用例数作分母。';
  sheet.getRange(`A${row}`).values = [[note]];
  sheet.getRange(`A${row}:${columnName(columns)}${row}`).format = { wrapText: true, rowHeight: includeTaskTiming ? 44 : 34, font: { size: 10, color: COLORS.text }, verticalAlignment: 'center' };
}

function markPartial(sheet, row, column, observation) {
  if (observation.partial && observation.value !== null) sheet.getRange(`${columnName(column)}${row}`).format.fill = COLORS.amber;
}


function styleTitle(sheet, row, lastColumn, title) {
  const end = columnName(lastColumn);
  sheet.mergeCells(`A${row}:${end}${row}`);
  const range = sheet.getRange(`A${row}:${end}${row}`);
  range.values = [[title]];
  range.format = {
    fill: COLORS.navy,
    font: { bold: true, color: COLORS.white, size: 16 },
    verticalAlignment: "center",
    horizontalAlignment: "left",
  };
  range.format.rowHeight = 30;
}


function styleSection(sheet, row, lastColumn, title) {
  const end = columnName(lastColumn);
  sheet.mergeCells(`A${row}:${end}${row}`);
  const range = sheet.getRange(`A${row}:${end}${row}`);
  range.values = [[title]];
  range.format = {
    fill: COLORS.lightBlue,
    font: { bold: true, color: COLORS.navy, size: 12 },
    verticalAlignment: "center",
  };
  range.format.rowHeight = 24;
}


function writeTable(sheet, startRow, headers, rows, options = {}) {
  const endColumn = columnName(headers.length);
  sheet.getRange(`A${startRow}:${endColumn}${startRow}`).values = [headers];
  const header = sheet.getRange(`A${startRow}:${endColumn}${startRow}`);
  header.format = {
    fill: COLORS.blue,
    font: { bold: true, color: COLORS.white },
    wrapText: true,
    horizontalAlignment: "center",
    verticalAlignment: "center",
    borders: { preset: "all", style: "thin", color: COLORS.border },
  };
  header.format.rowHeight = 34;
  if (rows.length) {
    const values = rows.map(row => row.map(shown));
    sheet.getRange(`A${startRow + 1}:${endColumn}${startRow + rows.length}`).values = values;
    const dataRange = sheet.getRange(`A${startRow + 1}:${endColumn}${startRow + rows.length}`);
    dataRange.format = {
      font: { color: COLORS.text },
      verticalAlignment: "center",
      borders: {
        insideHorizontal: { style: "thin", color: COLORS.border },
        bottom: { style: "thin", color: COLORS.border },
      },
    };
    if (options.scoreStartColumn) {
      const scoreStart = columnName(options.scoreStartColumn);
      const scoreEnd = columnName(options.scoreEndColumn ?? headers.length);
      const scoreRange = sheet.getRange(`${scoreStart}${startRow + 1}:${scoreEnd}${startRow + rows.length}`);
      scoreRange.format.numberFormat = "0.00";
      scoreRange.conditionalFormats.add("colorScale", {
        thresholds: [0, 50, 100],
        colors: ["#F8696B", "#FFEB84", "#63BE7B"],
      });
    }
  }
  return startRow + rows.length;
}


function groupedColumns(entries, secondaryPrimary, primaryLabels) {
  const groups = [];
  entries.forEach(([key], index) => {
    const primaryKey = secondaryPrimary[key] ?? "other";
    const previous = groups.at(-1);
    if (previous?.key === primaryKey) {
      previous.endColumn = index + 3;
      return;
    }
    groups.push({
      key: primaryKey,
      label: primaryLabels[primaryKey] ?? "其他",
      startColumn: index + 3,
      endColumn: index + 3,
      color: GROUP_COLORS[primaryKey] ?? GROUP_COLORS.other,
    });
  });
  return groups;
}


function groupedHeaderStyle(color) {
  return {
    fill: color,
    font: { bold: true, color: COLORS.white },
    wrapText: true,
    horizontalAlignment: "center",
    verticalAlignment: "center",
    borders: { preset: "all", style: "thin", color: COLORS.border },
  };
}


function writeGroupedTable(sheet, startRow, headers, rows, groups, options = {}) {
  const fixedColumnCount = options.fixedColumnCount ?? 2;
  for (let column = 1; column <= fixedColumnCount; column += 1) {
    const name = columnName(column);
    sheet.mergeCells(`${name}${startRow}:${name}${startRow + 1}`);
    const range = sheet.getRange(`${name}${startRow}:${name}${startRow + 1}`);
    range.values = [[headers[column - 1]]];
    range.format = groupedHeaderStyle(COLORS.blue);
  }
  for (const group of groups) {
    const start = columnName(group.startColumn);
    const end = columnName(group.endColumn);
    if (group.startColumn < group.endColumn) {
      sheet.mergeCells(`${start}${startRow}:${end}${startRow}`);
    }
    const groupRange = sheet.getRange(`${start}${startRow}:${end}${startRow}`);
    groupRange.values = [[group.label]];
    groupRange.format = groupedHeaderStyle(group.color);
    const metricRange = sheet.getRange(`${start}${startRow + 1}:${end}${startRow + 1}`);
    metricRange.values = [headers.slice(group.startColumn - 1, group.endColumn)];
    metricRange.format = groupedHeaderStyle(group.color);
  }
  sheet.getRange(`A${startRow}:${columnName(headers.length)}${startRow}`).format.rowHeight = 24;
  sheet.getRange(`A${startRow + 1}:${columnName(headers.length)}${startRow + 1}`).format.rowHeight = options.headerRowHeight ?? 42;

  if (rows.length) {
    const dataStart = startRow + 2;
    const dataEnd = dataStart + rows.length - 1;
    const endColumn = columnName(headers.length);
    sheet.getRange(`A${dataStart}:${endColumn}${dataEnd}`).values = rows.map(row => row.map(shown));
    const dataRange = sheet.getRange(`A${dataStart}:${endColumn}${dataEnd}`);
    dataRange.format = {
      font: { color: COLORS.text },
      verticalAlignment: "center",
      borders: {
        insideHorizontal: { style: "thin", color: COLORS.border },
        bottom: { style: "thin", color: COLORS.border },
      },
    };
    if (options.scoreStartColumn) {
      const scoreStart = columnName(options.scoreStartColumn);
      const scoreEnd = columnName(options.scoreEndColumn ?? headers.length);
      const scoreRange = sheet.getRange(`${scoreStart}${dataStart}:${scoreEnd}${dataEnd}`);
      scoreRange.format.numberFormat = "0.00";
      scoreRange.conditionalFormats.add("colorScale", {
        thresholds: [0, 50, 100],
        colors: ["#F8696B", "#FFEB84", "#63BE7B"],
      });
    }
  }
  return startRow + 1 + rows.length;
}


function applyWidths(sheet, widths) {
  for (const [column, width] of Object.entries(widths)) {
    sheet.getRange(`${column}:${column}`).format.columnWidth = width;
  }
}


function normalizeAccuracy(value) {
  if (value === null || value === undefined) return null;
  return value <= 1 ? value * 100 : value;
}


function addScoreScale(sheet, rangeAddress) {
  sheet.getRange(rangeAddress).conditionalFormats.add("colorScale", {
    thresholds: [0, 50, 100],
    colors: ["#F8696B", "#FFEB84", "#63BE7B"],
  });
}


function buildArtifactsWebsiteSheet(workbook, data) {
  data = { ...data, units: scoreOrder(data.units) };
  const sheet = workbook.worksheets.add("站点评测指标");
  sheet.showGridLines = false;
  const headers = [
    "模型", "Harness", "推理强度", "总平均分", "用例数", "正常完成数", "执行错误数", "超时数", "评测异常数",
    "完成率", "总请求数", "工具调用数", "总tokens", "总成本(USD)", "任务耗时(s)", "流程耗时(s)",
  ];
  styleTitle(sheet, 1, headers.length, `ArtifactsBench Web 站点端到端评测指标 · ${data.batch_id}`);
  styleSection(sheet, 3, headers.length, "总分与执行概况（无功能和美观度维度）");
  const rows = data.units.map(unit => [
    unit.model, unit.harness, unit.reasoning_effort, unit.total_average_score, unit.case_count,
    unit.completed_count, unit.execution_error_count, unit.timeout_count, unit.evaluation_error_count,
    unit.completion_rate, unit.total_requests, unit.tool_call_count, metricDisplay(unit, 'total_tokens', unit.total_tokens).value,
    unit.total_cost_usd, unit.total_agent_duration_seconds, unit.total_duration_seconds,
  ]);
  writeTable(sheet, 4, headers, rows, { scoreStartColumn: 4, scoreEndColumn: 4 });
  if (rows.length) {
    const end = 4 + rows.length;
    sheet.getRange(`D5:D${end}`).format.numberFormat = "0.00";
    sheet.getRange(`E5:I${end}`).format.numberFormat = "#,##0";
    sheet.getRange(`J5:J${end}`).format.numberFormat = "0.00";
    sheet.getRange(`K5:M${end}`).format.numberFormat = "#,##0";
    sheet.getRange(`N5:N${end}`).format.numberFormat = "$0.000000";
    sheet.getRange(`O5:P${end}`).format.numberFormat = "#,##0.000";
    data.units.forEach((unit, index) => markPartial(sheet, index + 5, 13, metricDisplay(unit, 'total_tokens', unit.total_tokens)));
  }
  applyWidths(sheet, { A: 22, B: 18, C: 14, D: 14, E: 11, F: 13, G: 13, H: 11, I: 13, J: 12, K: 14, L: 14, M: 14, N: 16, O: 14, P: 14 });
  subtotalNote(sheet, 6 + rows.length, headers.length);
  sheet.freezePanes.freezeRows(4);
  sheet.freezePanes.freezeColumns(2);
  return sheet;
}


function buildWebsiteSheet(workbook, data) {
  if (data.metric_profile === ARTIFACTSBENCH_PROFILE) {
    return buildArtifactsWebsiteSheet(workbook, data);
  }
  data = { ...data, units: scoreOrder(data.units) };
  const sheet = workbook.worksheets.add("站点评测指标");
  sheet.showGridLines = false;
  const threeD = data.metric_profile === WEB_3D_PROFILE;
  const summaryHeaders = threeD ? data.overview_columns.map(([label]) => label) : [
    "模型", "Harness", "推理强度", "总平均分", "得分率", "满分率", "美观度总分",
    "用例数", "正常完成数", "执行错误数", "超时数", "评测异常数", "完成率",
    "总请求数", "工具调用数", "总tokens", "总成本(USD)", "任务耗时(s)", "流程耗时(s)",
  ];
  const primaryEntries = Object.entries(data.labels.primary);
  const secondaryEntries = Object.entries(data.labels.secondary);
  const aestheticPrimaryEntries = Object.entries(data.labels.aesthetic_primary ?? {});
  const aestheticSecondaryEntries = Object.entries(data.labels.aesthetic_secondary ?? {});
  const widestTable = Math.max(summaryHeaders.length, secondaryEntries.length + 2, aestheticSecondaryEntries.length + 2);
  styleTitle(sheet, 1, widestTable, data.scope ? 'Web 四客户端五题验收汇总' : `Web 站点端到端评测指标 · ${data.batch_id}`);
  if (data.scope_note) {
    sheet.mergeCells(`A2:${columnName(widestTable)}2`);
    sheet.getRange('A2').values = [[data.scope_note]];
    sheet.getRange(`A2:${columnName(widestTable)}2`).format = {wrapText: true, rowHeight: 34, font: {size: 10, color: COLORS.text}, verticalAlignment: 'center'};
  }
  styleSection(sheet, 3, summaryHeaders.length, "结果与效率指标");
  const overviewResources = {
    total_tokens: "total_tokens", total_requests: "request_count",
    tool_call_count: "call_count", total_agent_duration_seconds: "agent_duration_seconds",
  };
  const summaryRows = threeD
    ? data.units.map(unit => data.overview_columns.map(([, key]) => key in overviewResources
      ? metricDisplay(unit, overviewResources[key], unit[key]).value : unit[key]))
    : data.units.map(unit => [
    unit.model, unit.harness, unit.reasoning_effort, unit.total_average_score, unit.score_rate,
    unit.strict_full_score_rate, unit.aesthetic_score,
    unit.case_count, unit.completed_count, unit.execution_error_count,
    unit.timeout_count, unit.evaluation_error_count, unit.completion_rate,
    unit.total_requests, unit.tool_call_count, metricDisplay(unit, 'total_tokens', unit.total_tokens).value,
    unit.total_cost_usd, unit.total_agent_duration_seconds, unit.total_duration_seconds,
  ]);
  let lastRow = writeTable(sheet, 4, summaryHeaders, summaryRows, { scoreStartColumn: 4, scoreEndColumn: threeD ? 4 : 7 });
  const summaryStart = 5;
  const summaryEnd = 4 + summaryRows.length;
  if (threeD && summaryRows.length) {
    data.overview_columns.forEach(([, key], index) => {
      if (index < 3) return;
      const column = columnName(index + 1);
      const decimal = ["total_average_score", "completion_rate", "strict_full_score_rate", "total_agent_duration_seconds"].includes(key);
      sheet.getRange(`${column}${summaryStart}:${column}${summaryEnd}`).format.numberFormat = decimal ? "0.00" : "#,##0";
      if (key in overviewResources) {
        data.units.forEach((unit, row) => markPartial(sheet, row + summaryStart, index + 1,
          metricDisplay(unit, overviewResources[key], unit[key])));
      }
    });
  } else if (summaryRows.length) {
    sheet.getRange(`D${summaryStart}:G${summaryEnd}`).format.numberFormat = "0.00";
    sheet.getRange(`H${summaryStart}:L${summaryEnd}`).format.numberFormat = "#,##0";
    sheet.getRange(`M${summaryStart}:M${summaryEnd}`).format.numberFormat = "0.00";
    sheet.getRange(`N${summaryStart}:P${summaryEnd}`).format.numberFormat = "#,##0";
    sheet.getRange(`Q${summaryStart}:Q${summaryEnd}`).format.numberFormat = "$0.000000";
    sheet.getRange(`R${summaryStart}:S${summaryEnd}`).format.numberFormat = "#,##0.000";
    data.units.forEach((unit, index) => markPartial(sheet, index + summaryStart, 16, metricDisplay(unit, 'total_tokens', unit.total_tokens)));
    addScoreScale(sheet, `M${summaryStart}:M${summaryEnd}`);
  }

  subtotalNote(sheet, lastRow + 2, summaryHeaders.length);
  lastRow += 2;
  let sectionRow = lastRow + 2;
  const primaryHeaders = ["模型@Harness", "总平均分", ...primaryEntries.map(([key, label]) =>
    threeD ? `${label}（${data.primary_weights[key]}%）` : label)];
  styleSection(sheet, sectionRow, primaryHeaders.length, "站点评测一级维度汇总");
  const primaryRows = data.units.map(unit => [
    unit.unit, unit.total_average_score,
    ...primaryEntries.map(([key]) => unit.primary_dimensions[key]),
  ]);
  lastRow = writeTable(sheet, sectionRow + 1, primaryHeaders, primaryRows, { scoreStartColumn: 2 });

  sectionRow = lastRow + 2;
  const secondaryHeaders = ["模型@Harness", "总平均分", ...secondaryEntries.map(([, label]) => label)];
  styleSection(sheet, sectionRow, secondaryHeaders.length, "站点评测二级维度汇总");
  const secondaryRows = data.units.map(unit => [
    unit.unit, unit.total_average_score,
    ...secondaryEntries.map(([key]) => unit.secondary_dimensions[key]),
  ]);
  const secondaryGroups = groupedColumns(
    secondaryEntries,
    data.labels.secondary_primary ?? {},
    data.labels.primary ?? {},
  );
  lastRow = writeGroupedTable(
    sheet,
    sectionRow + 1,
    secondaryHeaders,
    secondaryRows,
    secondaryGroups,
    { scoreStartColumn: 2 },
  );

  if (threeD) {
    sectionRow = lastRow + 2;
    const coverageHeaders = ["模型@Harness", "用例数", ...secondaryEntries.map(([, label]) => label)];
    styleSection(sheet, sectionRow, coverageHeaders.length, "3D 二级维度适用用例数");
    writeGroupedTable(sheet, sectionRow + 1, coverageHeaders, data.units.map(unit => [
      unit.unit, unit.case_count, ...secondaryEntries.map(([key]) => unit.applicable_secondary[key]),
    ]), secondaryGroups);
    applyWidths(sheet, { A: 32, B: 19, C: 19, D: 19, E: 18, F: 18, G: 18, H: 18, I: 18, J: 18, K: 18, L: 18, M: 18, N: 18, O: 18, P: 22 });
    sheet.freezePanes.freezeRows(4);
    sheet.freezePanes.freezeColumns(2);
    return sheet;
  }

  sectionRow = lastRow + 2;
  const aestheticPrimaryHeaders = ["模型@Harness", "美观度总分", ...aestheticPrimaryEntries.map(([, label]) => label)];
  styleSection(sheet, sectionRow, aestheticPrimaryHeaders.length, "美观度一级维度汇总");
  const aestheticPrimaryRows = data.units.map(unit => [
    unit.unit, unit.aesthetic_score,
    ...aestheticPrimaryEntries.map(([key]) => unit.aesthetic_primary_dimensions[key]),
  ]);
  lastRow = writeTable(sheet, sectionRow + 1, aestheticPrimaryHeaders, aestheticPrimaryRows, { scoreStartColumn: 2 });

  sectionRow = lastRow + 2;
  let finalDimensionRow;
  if (data.aesthetic_rubric_id === "web-aesthetic-v2") {
    styleSection(sheet, sectionRow, 6, "美观度 v2 · 未评分不补零，硬伤不额外扣分，逐题诊断见用例对比明细");
    finalDimensionRow = writeTable(sheet, sectionRow + 1, ["模型@Harness", "已评", "未评分", "有硬伤的用例"],
      data.units.map(unit => [unit.unit, unit.aesthetic_sample_count, unit.aesthetic_not_scored_count, unit.aesthetic_hard_issue_count]));
  } else {
    const aestheticSecondaryHeaders = [
      "模型@Harness", "美观度总分", ...aestheticSecondaryEntries.map(([, label]) => `${label} 平均分`),
    ];
    styleSection(sheet, sectionRow, aestheticSecondaryHeaders.length, "美观度二级维度汇总（MET=100、PARTIAL=50、UNMET=0，NA 不计入分母）");
    const aestheticSecondaryRows = data.units.map(unit => [
      unit.unit, unit.aesthetic_score,
      ...aestheticSecondaryEntries.map(([key]) => unit.aesthetic_secondary_dimensions[key]?.average_score),
    ]);
    const aestheticSecondaryGroups = groupedColumns(
      aestheticSecondaryEntries,
      data.labels.aesthetic_secondary_primary ?? {},
      data.labels.aesthetic_primary ?? {},
    );
    finalDimensionRow = writeGroupedTable(
      sheet,
      sectionRow + 1,
      aestheticSecondaryHeaders,
      aestheticSecondaryRows,
      aestheticSecondaryGroups,
      { scoreStartColumn: 2, headerRowHeight: 58 },
    );
  }
  if (data.scope && data.source_reports) {
    styleSection(sheet, finalDimensionRow + 2, 5, '客户端验收配置与题目范围');
    writeTable(sheet, finalDimensionRow + 3, ['Harness', '客户端版本', '被测模型/档位', '题数', '用例编号'], data.units.map(unit => [
      unit.harness, unit.client_version, unit.model, unit.case_count,
      data.source_reports.find(source => source.harness === unit.harness)?.task_ids.map(id => id.match(/task_(\d+)/)?.[1] ?? id).join('、'),
    ]));
  }
  applyWidths(sheet, { A: 34, B: 18, C: 14, D: 13, E: 12, F: 12, G: 14, H: 11, I: 13, J: 13, K: 11, L: 13, M: 12, N: 14, O: 14, P: 14, Q: 16, R: 14, S: 14, T: 14, U: 14, V: 14, W: 16, X: 16, Y: 16, Z: 16 });
  for (let column = 27; column <= widestTable; column += 1) {
    const name = columnName(column);
    sheet.getRange(`${name}:${name}`).format.columnWidth = 18;
  }
  sheet.freezePanes.freezeRows(4);
  sheet.freezePanes.freezeColumns(2);
  return sheet;
}


function buildEfficiencySheet(workbook, data) {
  const sheet = workbook.worksheets.add("效率对比");
  sheet.showGridLines = false;
  styleTitle(sheet, 1, TOKEN_HEADERS.length, 'Web 站点效率对比');
  styleSection(sheet, 3, TOKEN_HEADERS.length, 'Token 对比（总 Token 升序，缺失值置末）');
  const token = tokenComparison(data);
  let end = writeTable(sheet, 4, TOKEN_HEADERS, token.rows);
  if (token.rows.length) {
    sheet.getRange(`B5:H${end}`).format.numberFormat = '#,##0';
    sheet.getRange(`C5:C${end}`).format.numberFormat = '#,##0.00';
    sheet.getRange(`I5:I${end}`).format.numberFormat = '0.00%';
    token.cells.forEach((row, i) => row.forEach((cell, j) => markPartial(sheet, i + 5, j + 2, cell)));
  }
  const timing = timingComparison(data);
  const timingHeaderRow = end + 4;
  styleSection(sheet, timingHeaderRow - 1, TIMING_HEADERS.length, '任务耗时对比（任务耗时升序，缺失值置末）');
  end = writeTable(sheet, timingHeaderRow, TIMING_HEADERS, timing.rows);
  if (timing.rows.length) sheet.getRange(`B${timingHeaderRow + 1}:E${end}`).format.numberFormat = '#,##0.000';
  timing.cells.forEach((row, i) => row.forEach((cell, j) => markPartial(sheet, i + timingHeaderRow + 1, j + 2, cell)));
  subtotalNote(sheet, end + 2, TOKEN_HEADERS.length, true);
  writeResourceCoverage(sheet, end + 4, scoreOrder(data.units));
  applyWidths(sheet, { A: 34, B: 20, C: 20, D: 22, E: 20, F: 22, G: 22, H: 20, I: 18 });
  sheet.freezePanes.freezeRows(4);
  sheet.freezePanes.freezeColumns(1);
  return sheet;
}


function buildDifficultySheet(workbook, data) {
  const sheet = workbook.worksheets.add("难度对比");
  sheet.showGridLines = false;
  const headers = ["模型@Harness", "总平均分", ...data.difficulty_values.map(difficulty =>
    data.metric_profile === WEB_3D_PROFILE
      ? `${difficulty}平均分（${data.difficulty_rows[0].difficulties[difficulty].count}例）`
      : `${difficulty}平均分`)];
  styleTitle(sheet, 1, headers.length, "Web 站点难度对比");
  const rows = scoreOrder(data.difficulty_rows).map(row => [
    row.unit, row.total_average_score,
    ...data.difficulty_values.map(difficulty => row.difficulties[difficulty].score),
  ]);
  writeTable(sheet, 3, headers, rows, { scoreStartColumn: 2 });
  applyWidths(sheet, { A: 30, B: 14, C: 14, D: 14, E: 14, F: 14 });
  sheet.freezePanes.freezeRows(3);
  sheet.freezePanes.freezeColumns(1);
  return sheet;
}


function buildDetailSheet(workbook, data) {
  const sheet = workbook.worksheets.add("用例对比明细");
  sheet.showGridLines = false;
  const primaryEntries = Object.entries(data.labels.primary);
  const secondaryEntries = Object.entries(data.labels.secondary);
  const detailed = data.metric_profile !== ARTIFACTSBENCH_PROFILE;
  const threeD = data.metric_profile === WEB_3D_PROFILE;
  const baseHeaders = [
    "用例ID", "用例名称", "难度", "模型", "Harness", "推理强度", "模型@Harness", "执行状态", "评测状态",
    "总分",
  ];
  const resourceHeaders = ["任务耗时(s)", "流程耗时(s)", "总tokens", "请求数", "成本(USD)", "工具调用数", "格式准确率", "输入tokens", "输出tokens", "缓存读取Token", "缓存写入Token", "采集说明"];
  const graded = data.aesthetic_rubric_id === "web-aesthetic-v2";
  const gradeLabels = Object.entries(data.labels.aesthetic_primary ?? {});
  const gradeHeaders = graded ? [...gradeLabels.map(([, name]) => name), "美观度硬伤", "美观度未评分原因"] : [];
  const detailExtras = threeD ? ["加权原分", "封顶核心项"] : detailed ? ["美观度总分"] : [];
  const headers = [...baseHeaders, ...detailExtras, ...gradeHeaders, ...resourceHeaders,
    ...primaryEntries.map(([, label]) => label), ...secondaryEntries.map(([, label]) => label)];
  styleTitle(sheet, 1, headers.length, "Web 站点用例对比明细");
  const rows = data.detail_rows.map(row => {
    const base = [
      row.task_id, row.task_name, row.difficulty, row.model, row.harness, row.reasoning_effort, row.unit,
      row.execution_status, row.evaluation_status, row.total_score,
    ];
    const resources = [
      row.resource_metrics?.agent_duration_seconds,
      row.resource_metrics ? row.resource_metrics.duration_seconds : row.duration_seconds,
      row.resource_metrics ? row.resource_metrics.total_tokens : row.total_tokens,
      row.resource_metrics ? row.resource_metrics.request_count : row.request_count, row.cost_usd,
      row.resource_metrics ? row.resource_metrics.call_count : row.tool_call_count, normalizeAccuracy(row.format_accuracy),
      row.resource_metrics ? row.resource_metrics.input_tokens : row.input_tokens,
      row.resource_metrics ? row.resource_metrics.output_tokens : row.output_tokens,
      row.resource_metrics?.cache_read_input_tokens, row.resource_metrics?.cache_creation_input_tokens,
      collectionNote(row.resource_collection),
    ];
    const extras = threeD ? [row.core_zero_cap?.weighted_score, row.core_zero_cap?.zero_keys?.join("、")]
      : detailed ? [row.aesthetic_score] : [];
    const gradeCells = graded ? [...gradeLabels.map(([key]) => row.aesthetic_grades[key]),
      row.aesthetic_hard_issue_text || null, row.aesthetic_reason] : [];
    return [...base, ...extras, ...gradeCells, ...resources,
      ...primaryEntries.map(([key]) => row.primary_dimensions[key]), ...secondaryEntries.map(([key]) => row.secondary_dimensions[key])];
  });
  writeTable(sheet, 3, headers, rows);
  const offset = detailExtras.length + gradeHeaders.length;
  if (rows.length) {
    const end = 3 + rows.length;
    sheet.getRange(`J4:${detailed ? "K" : "J"}${end}`).format.numberFormat = "0.00";
    if (graded) sheet.getRange(`K4:K${end}`).format.numberFormat = "0.0";
    sheet.getRange(`${columnName(11 + offset)}4:${columnName(12 + offset)}${end}`).format.numberFormat = "0.000";
    sheet.getRange(`${columnName(13 + offset)}4:${columnName(14 + offset)}${end}`).format.numberFormat = "#,##0";
    sheet.getRange(`${columnName(15 + offset)}4:${columnName(15 + offset)}${end}`).format.numberFormat = "$0.000000";
    sheet.getRange(`${columnName(16 + offset)}4:${columnName(16 + offset)}${end}`).format.numberFormat = "#,##0";
    sheet.getRange(`${columnName(17 + offset)}4:${columnName(17 + offset)}${end}`).format.numberFormat = "0.00";
    sheet.getRange(`${columnName(18 + offset)}4:${columnName(21 + offset)}${end}`).format.numberFormat = "#,##0";
    addScoreScale(sheet, `J4:J${end}`);
    if (detailed && headers.length > 22 + offset) {
      addScoreScale(sheet, `${columnName(23 + offset)}4:${columnName(headers.length)}${end}`);
    }
  }
  applyWidths(sheet, { A: 70, B: 30, C: 10, D: 18, E: 18, F: 14, G: 30, H: 16, I: 16, J: 12, K: 14, L: 12, M: 14, N: 12, O: 14, P: 14, Q: 14, R: 14, S: 14 });
  for (let column = 19 + offset; column <= headers.length; column += 1) {
    const name = columnName(column);
    sheet.getRange(`${name}:${name}`).format.columnWidth = 13;
  }
  if (graded) {
    sheet.getRange("R:S").format.columnWidth = 52;
    sheet.getRange("T:AD").format.columnWidth = 15;
    if (rows.length) sheet.getRange(`L4:Q${3 + rows.length}`).format.horizontalAlignment = "center";
    if (rows.length) sheet.getRange(`R4:S${3 + rows.length}`).format.wrapText = true;
  }
  const noteColumn = columnName(22 + offset);
  sheet.getRange(`${noteColumn}:${noteColumn}`).format.columnWidth = 44;
  if (rows.length) {
    sheet.getRange(`${noteColumn}4:${noteColumn}${3 + rows.length}`).format.wrapText = true;
    sheet.getRange(`A4:${columnName(headers.length)}${3 + rows.length}`).format.rowHeight = 42;
    if (graded) {
      for (const [index, item] of data.detail_rows.entries()) {
        const length = Math.max(item.aesthetic_hard_issue_text?.length || 0, item.aesthetic_reason?.length || 0);
        if (length > 46) sheet.getRange(`R${index + 4}:S${index + 4}`).format.rowHeight = Math.min(400, Math.ceil(length / 23) * 18);
      }
    }
  }
  sheet.freezePanes.freezeRows(3);
  sheet.freezePanes.freezeColumns(2);
  return sheet;
}


async function main() {
  const args = argsFrom(process.argv.slice(2));
  if (args["skip-preview"] !== undefined && !["true", "false"].includes(args["skip-preview"])) {
    throw new Error("--skip-preview 只接受 true 或 false");
  }
  const skipPreview = args["skip-preview"] === "true";
  const data = JSON.parse(await fs.readFile(args.input, "utf8"));
  if (data.schema_version !== "wildclawbench.web-e2e-report-data/v1") {
    throw new Error(`不兼容的 report data schema: ${data.schema_version}`);
  }

  const workbook = Workbook.create();
  buildWebsiteSheet(workbook, data);
  buildEfficiencySheet(workbook, data);
  buildDifficultySheet(workbook, data);
  buildDetailSheet(workbook, data);
  workbook.recalculate();

  await fs.mkdir(path.dirname(args.output), { recursive: true });
  await fs.mkdir(args["preview-dir"], { recursive: true });
  if (!skipPreview) {
    for (const sheetName of ["站点评测指标", "效率对比", "难度对比", "用例对比明细"]) {
      const preview = await workbook.render({ sheetName, autoCrop: "all", scale: 1, format: "png" });
      await fs.writeFile(
        path.join(args["preview-dir"], `${sheetName}.png`),
        new Uint8Array(await preview.arrayBuffer()),
      );
    }
  }

  const inspection = await workbook.inspect({
    kind: "sheet",
    include: "id,name",
    maxChars: 2000,
  });
  const errors = await workbook.inspect({
    kind: "match",
    searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
    options: { useRegex: true, maxResults: 100 },
    summary: "final formula error scan",
  });
  const keyRanges = [
    ["站点评测指标", data.metric_profile === ARTIFACTSBENCH_PROFILE
      ? `A1:P${4 + data.units.length}`
      : `A1:${columnName(Math.max(19, 2 + Object.keys(data.labels.secondary).length, 2 + Object.keys(data.labels.aesthetic_secondary ?? {}).length))}${18 + 5 * data.units.length}`],
    ["效率对比", `A1:I${16 + 2 * data.units.length}`],
    ["难度对比", `A1:${columnName(2 + data.difficulty_values.length)}${3 + data.difficulty_rows.length}`],
    ["用例对比明细", `A1:${columnName((data.metric_profile === ARTIFACTSBENCH_PROFILE ? 22 : data.metric_profile === WEB_3D_PROFILE ? 24 : data.aesthetic_rubric_id === "web-aesthetic-v2" ? 31 : 23) + Object.keys(data.labels.primary).length + Object.keys(data.labels.secondary).length)}${3 + data.detail_rows.length}`],
  ];
  const tableChecks = [];
  for (const [sheetId, range] of keyRanges) {
    const check = await workbook.inspect({
      kind: "table",
      sheetId,
      range,
      include: "values,formulas",
      tableMaxRows: 8,
      tableMaxCols: 30,
      maxChars: 5000,
    });
    tableChecks.push(check.ndjson);
  }
  const output = await SpreadsheetFile.exportXlsx(workbook);
  await output.save(args.output);
  console.log(JSON.stringify({
    status: "PASS",
    output: args.output,
    preview_status: skipPreview ? "EXTERNAL_REQUIRED" : "COMPLETED",
    sheets: inspection.ndjson,
    formula_error_scan: errors.ndjson,
    key_range_checks: tableChecks,
  }));
}


// artifact-tool 的异步桥接在渲染阶段可能短暂没有活跃句柄。保持一个引用句柄，
// 避免 Node 在入口 Promise 尚未完成时以退出码 13 提前结束。
const entrypointKeepAlive = setInterval(() => {}, 1_000);
try {
  await main();
} finally {
  clearInterval(entrypointKeepAlive);
}
