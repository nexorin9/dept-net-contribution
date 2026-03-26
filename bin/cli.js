#!/usr/bin/env node
"use strict";
/**
 * 科室净贡献度排行系统 - TypeScript CLI 入口
 *
 * 使用 commander 解析命令行参数，调用 Python 后端进行分析，
 * 支持多种输出格式（text/markdown/json）。
 */
var __createBinding = (this && this.__createBinding) || (Object.create ? (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    var desc = Object.getOwnPropertyDescriptor(m, k);
    if (!desc || ("get" in desc ? !m.__esModule : desc.writable || desc.configurable)) {
      desc = { enumerable: true, get: function() { return m[k]; } };
    }
    Object.defineProperty(o, k2, desc);
}) : (function(o, m, k, k2) {
    if (k2 === undefined) k2 = k;
    o[k2] = m[k];
}));
var __setModuleDefault = (this && this.__setModuleDefault) || (Object.create ? (function(o, v) {
    Object.defineProperty(o, "default", { enumerable: true, value: v });
}) : function(o, v) {
    o["default"] = v;
});
var __importStar = (this && this.__importStar) || (function () {
    var ownKeys = function(o) {
        ownKeys = Object.getOwnPropertyNames || function (o) {
            var ar = [];
            for (var k in o) if (Object.prototype.hasOwnProperty.call(o, k)) ar[ar.length] = k;
            return ar;
        };
        return ownKeys(o);
    };
    return function (mod) {
        if (mod && mod.__esModule) return mod;
        var result = {};
        if (mod != null) for (var k = ownKeys(mod), i = 0; i < k.length; i++) if (k[i] !== "default") __createBinding(result, mod, k[i]);
        __setModuleDefault(result, mod);
        return result;
    };
})();
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
const commander_1 = require("commander");
const child_process_1 = require("child_process");
const path = __importStar(require("path"));
const fs = __importStar(require("fs"));
const chalk_1 = __importDefault(require("chalk"));
const ora_1 = __importDefault(require("ora"));
const validators_js_1 = require("./validators.js");
// 版本号
const VERSION = '1.0.0';
// 默认数据目录
const DEFAULT_DATA_DIR = 'data';
// 格式化金额
function formatCurrency(amount) {
    if (amount >= 10000) {
        return (amount / 10000).toFixed(2) + '万';
    }
    return amount.toFixed(2) + '元';
}
// 格式化百分比
function formatPercent(value) {
    return value.toFixed(2) + '%';
}
// 格式化文本表格
function formatTextTable(departments, summary) {
    const lines = [];
    // 表头
    lines.push(chalk_1.default.bold('\n========================================'));
    lines.push(chalk_1.default.bold('           科室净贡献度排行榜'));
    lines.push(chalk_1.default.bold('========================================\n'));
    // 表头行
    const header = '  排行  科室名称        净贡献度      净利率    每床位      每人';
    lines.push(chalk_1.default.cyan(header));
    lines.push(chalk_1.default.cyan('-'.repeat(65)));
    // 数据行
    for (const dept of departments.sort((a, b) => a.rank - b.rank)) {
        const rankStr = dept.rank.toString().padStart(4);
        const nameStr = dept.dept_name.padEnd(10);
        const netContrib = formatCurrency(dept.net_contribution).padStart(10);
        const netMargin = formatPercent(dept.net_margin).padStart(8);
        const perBed = formatCurrency(dept.net_contribution_per_bed).padStart(10);
        const perStaff = formatCurrency(dept.net_contribution_per_staff).padStart(8);
        let rankColor = chalk_1.default.white;
        if (dept.rank <= 3) {
            rankColor = chalk_1.default.green;
        }
        else if (dept.rank >= departments.length - 2) {
            rankColor = chalk_1.default.red;
        }
        lines.push(`${rankColor(rankStr)}  ${nameStr}  ${netContrib}  ${netMargin}  ${perBed}  ${perStaff}`);
    }
    lines.push(chalk_1.default.cyan('-'.repeat(65)));
    // 汇总
    if (departments.length > 0) {
        lines.push(chalk_1.default.bold('\n全院汇总:'));
        lines.push(`  总收入: ${chalk_1.default.yellow(formatCurrency(summary.total_revenue))}`);
        lines.push(`  总成本: ${chalk_1.default.yellow(formatCurrency(summary.total_cost))}`);
        lines.push(`  净贡献度: ${chalk_1.default.green(formatCurrency(summary.total_net_contribution))}`);
        lines.push(`  全院净利率: ${chalk_1.default.cyan(formatPercent(summary.overall_margin))}`);
        if (summary.top_performer) {
            lines.push(`  最佳科室: ${chalk_1.default.green(summary.top_performer)}`);
        }
        if (summary.bottom_performer) {
            lines.push(`  需关注科室: ${chalk_1.default.red(summary.bottom_performer)}`);
        }
    }
    lines.push('');
    return lines.join('\n');
}
// 格式化 Markdown
function formatMarkdown(departments, summary) {
    const lines = [];
    lines.push('# 科室净贡献度分析报告\n');
    // 汇总信息
    if (summary) {
        lines.push('## 全院经营概览\n');
        lines.push(`| 指标 | 数值 |`);
        lines.push(`|------|------|`);
        lines.push(`| 总收入 | ${formatCurrency(summary.total_revenue)} |`);
        lines.push(`| 总成本 | ${formatCurrency(summary.total_cost)} |`);
        lines.push(`| 净贡献度 | ${formatCurrency(summary.total_net_contribution)} |`);
        lines.push(`| 全院净利率 | ${formatPercent(summary.overall_margin)} |`);
        lines.push(`| 最佳科室 | ${summary.top_performer} |`);
        lines.push(`| 需关注科室 | ${summary.bottom_performer} |`);
        lines.push('\n');
    }
    // 排行榜
    lines.push('## 科室净贡献度排行\n');
    lines.push('| 排行 | 科室 | 总收入 | 总成本 | 净贡献度 | 净利率 | 每床位 | 每人 |');
    lines.push('|------|------|--------|--------|----------|--------|--------|------|');
    for (const dept of departments.sort((a, b) => a.rank - b.rank)) {
        lines.push(`| ${dept.rank} | ${dept.dept_name} | ${formatCurrency(dept.total_revenue)} | ` +
            `${formatCurrency(dept.total_cost)} | ${formatCurrency(dept.net_contribution)} | ` +
            `${formatPercent(dept.net_margin)} | ${formatCurrency(dept.net_contribution_per_bed)} | ` +
            `${formatCurrency(dept.net_contribution_per_staff)} |`);
    }
    lines.push('\n');
    // 收入结构
    lines.push('## 收入结构分析\n');
    lines.push('| 科室 | 药品收入 | 检查收入 | 手术收入 | 诊疗收入 | 其他收入 |');
    lines.push('|------|----------|----------|----------|----------|----------|');
    for (const dept of departments.sort((a, b) => b.net_contribution - a.net_contribution)) {
        lines.push(`| ${dept.dept_name} | ${formatCurrency(dept.revenue_drug)} | ` +
            `${formatCurrency(dept.revenue_examination)} | ${formatCurrency(dept.revenue_surgery)} | ` +
            `${formatCurrency(dept.revenue_treatment)} | ${formatCurrency(dept.revenue_other)} |`);
    }
    lines.push('\n');
    // 成本结构
    lines.push('## 成本结构分析\n');
    lines.push('| 科室 | 人力成本 | 耗材成本 | 设备折旧 | 管理分摊 | 其他成本 |');
    lines.push('|------|----------|----------|----------|----------|----------|');
    for (const dept of departments.sort((a, b) => b.total_cost - a.total_cost)) {
        lines.push(`| ${dept.dept_name} | ${formatCurrency(dept.cost_personnel)} | ` +
            `${formatCurrency(dept.cost_consumable)} | ${formatCurrency(dept.cost_equipment)} | ` +
            `${formatCurrency(dept.cost_management)} | ${formatCurrency(dept.cost_other)} |`);
    }
    lines.push('\n');
    // 生成时间
    lines.push(`\n---\n*报告生成时间: ${new Date().toLocaleString('zh-CN')}*\n`);
    return lines.join('\n');
}
// 调用 Python 分析
function runPythonAnalysis(revenueFile, costFile, deptFile, options) {
    return new Promise((resolve, reject) => {
        // 找到项目根目录（CLI 所在目录的父目录的父目录）
        const projectRoot = path.resolve(__dirname, '..');
        // 构建 Python 命令
        const pythonArgs = [
            '-m', 'src.main',
            '--revenue', revenueFile,
            '--cost', costFile,
            '--departments', deptFile,
            '--format', 'json',
        ];
        if (options.dept) {
            pythonArgs.push('--dept', options.dept);
        }
        if (options.noLlm) {
            pythonArgs.push('--no-llm');
        }
        const spinner = (0, ora_1.default)('正在分析数据...').start();
        const proc = (0, child_process_1.spawn)('python', pythonArgs, {
            cwd: projectRoot,
            stdio: ['pipe', 'pipe', 'pipe'],
            shell: true,
        });
        let stdout = '';
        let stderr = '';
        proc.stdout.on('data', (data) => {
            stdout += data.toString();
        });
        proc.stderr.on('data', (data) => {
            stderr += data.toString();
        });
        proc.on('close', (code) => {
            spinner.stop();
            if (code !== 0) {
                reject(new Error(`Python 进程退出码 ${code}: ${stderr}`));
                return;
            }
            try {
                const result = JSON.parse(stdout);
                resolve(result);
            }
            catch (e) {
                reject(new Error(`JSON 解析失败: ${stdout}\n错误: ${e}`));
            }
        });
        proc.on('error', (err) => {
            spinner.stop();
            reject(new Error(`启动 Python 进程失败: ${err.message}`));
        });
    });
}
// 扫描批量数据目录
function scanBatchDirectory(batchDir) {
    const items = [];
    if (!fs.existsSync(batchDir)) {
        throw new Error(`批量处理目录不存在: ${batchDir}`);
    }
    const entries = fs.readdirSync(batchDir, { withFileTypes: true });
    for (const entry of entries) {
        if (!entry.isDirectory()) {
            continue;
        }
        const itemDir = path.join(batchDir, entry.name);
        const revenueFile = path.join(itemDir, 'revenue.json');
        const costFile = path.join(itemDir, 'cost.json');
        const deptFile = path.join(itemDir, 'departments.json');
        // 检查必需文件是否存在
        if (fs.existsSync(revenueFile) && fs.existsSync(costFile) && fs.existsSync(deptFile)) {
            items.push({
                name: entry.name,
                revenueFile,
                costFile,
                deptFile,
                outputFile: path.join(itemDir, 'report.md'),
            });
        }
    }
    return items;
}
// 处理批量数据
async function processBatch(batchDir, outputDir, format, noLlm) {
    const items = scanBatchDirectory(batchDir);
    if (items.length === 0) {
        throw new Error(`在目录 ${batchDir} 中未找到任何有效的数据集（每个数据集需包含 revenue.json、cost.json、departments.json）`);
    }
    // 确保输出目录存在
    if (!fs.existsSync(outputDir)) {
        fs.mkdirSync(outputDir, { recursive: true });
    }
    const results = [];
    const overallSpinner = (0, ora_1.default)(`开始批量处理 ${items.length} 个数据集...`).start();
    for (let i = 0; i < items.length; i++) {
        const item = items[i];
        const progressSpinner = (0, ora_1.default)(`[${i + 1}/${items.length}] 正在处理: ${item.name}`).start();
        try {
            // 验证数据
            const validationResult = (0, validators_js_1.validateAllDataFiles)(item.revenueFile, item.costFile, item.deptFile);
            if (!validationResult.valid) {
                progressSpinner.fail(`[${i + 1}/${items.length}] ${item.name} - 数据验证失败`);
                results.push({
                    name: item.name,
                    success: false,
                    error: '数据验证失败',
                });
                continue;
            }
            // 执行分析
            const result = await runPythonAnalysis(item.revenueFile, item.costFile, item.deptFile, {
                noLlm,
            });
            if (!result.success) {
                progressSpinner.fail(`[${i + 1}/${items.length}] ${item.name} - 分析失败`);
                results.push({
                    name: item.name,
                    success: false,
                    error: result.error,
                });
                continue;
            }
            // 生成报告
            let reportContent;
            if (format === 'json') {
                reportContent = JSON.stringify(result.data, null, 2);
            }
            else if (format === 'markdown') {
                reportContent = formatMarkdown(result.data.departments, result.data.summary);
            }
            else {
                reportContent = formatTextTable(result.data.departments, result.data.summary);
                if (result.data.dept_reports && result.data.dept_reports.length > 0) {
                    reportContent += chalk_1.default.bold('\n\n========== AI 经营分析 ==========\n');
                    for (const deptReport of result.data.dept_reports) {
                        reportContent += chalk_1.default.bold(`\n【${deptReport.dept_name}】\n`);
                        reportContent += deptReport.report + '\n';
                    }
                }
            }
            // 保存报告
            const outputFile = path.join(outputDir, `${item.name}_report.${format === 'markdown' ? 'md' : format}`);
            fs.writeFileSync(outputFile, reportContent, 'utf-8');
            progressSpinner.succeed(`[${i + 1}/${items.length}] ${item.name} - 完成`);
            results.push({
                name: item.name,
                success: true,
                summary: result.data.summary,
            });
        }
        catch (error) {
            progressSpinner.fail(`[${i + 1}/${items.length}] ${item.name} - ${error.message}`);
            results.push({
                name: item.name,
                success: false,
                error: error.message,
            });
        }
    }
    overallSpinner.stop();
    // 生成汇总报告
    const summaryReport = generateBatchSummaryReport(results, outputDir);
    return { results, summaryReport };
}
// 生成批量处理汇总报告
function generateBatchSummaryReport(results, outputDir) {
    const lines = [];
    const successfulResults = results.filter((r) => r.success);
    const failedResults = results.filter((r) => !r.success);
    lines.push('# 批量处理汇总报告\n');
    lines.push(`\n生成时间: ${new Date().toLocaleString('zh-CN')}\n`);
    // 处理概况
    lines.push('## 处理概况\n');
    lines.push(`- 总数据集: ${results.length}`);
    lines.push(`- 成功: ${successfulResults.length}`);
    lines.push(`- 失败: ${failedResults.length}\n`);
    // 成功的数据集汇总
    if (successfulResults.length > 0) {
        lines.push('## 成功数据集汇总\n');
        // 汇总表
        lines.push('| 数据集 | 总收入 | 总成本 | 净贡献度 | 净利率 |');
        lines.push('|--------|--------|--------|----------|--------|');
        let totalRevenue = 0;
        let totalCost = 0;
        let totalNetContribution = 0;
        for (const result of successfulResults) {
            const summary = result.summary;
            totalRevenue += summary.total_revenue;
            totalCost += summary.total_cost;
            totalNetContribution += summary.total_net_contribution;
            lines.push(`| ${result.name} | ${formatCurrency(summary.total_revenue)} | ` +
                `${formatCurrency(summary.total_cost)} | ${formatCurrency(summary.total_net_contribution)} | ` +
                `${formatPercent(summary.overall_margin)} |`);
        }
        lines.push('| **全院合计** | **' + formatCurrency(totalRevenue) + '** | **' + formatCurrency(totalCost) + '** | **' + formatCurrency(totalNetContribution) + '** | **' + formatPercent(totalNetContribution / totalRevenue * 100) + '** |\n');
    }
    // 失败的数据集
    if (failedResults.length > 0) {
        lines.push('## 失败数据集\n');
        for (const result of failedResults) {
            lines.push(`- ${result.name}: ${result.error}`);
        }
        lines.push('');
    }
    const summaryContent = lines.join('\n');
    // 保存汇总报告
    const summaryFile = path.join(outputDir, 'batch_summary.md');
    fs.writeFileSync(summaryFile, summaryContent, 'utf-8');
    return summaryContent;
}
// 主程序
async function main() {
    commander_1.program
        .name('dept-contribution')
        .description('科室净贡献度排行系统 - 汇总各科室收入成本数据，计算科室净贡献度排行和趋势')
        .version(VERSION)
        .addOption(new commander_1.Option('-i, --input <path>', '数据目录路径')
        .default(DEFAULT_DATA_DIR))
        .addOption(new commander_1.Option('-r, --revenue <file>', '收入数据文件')
        .default('data/sample_revenue.json'))
        .addOption(new commander_1.Option('-c, --cost <file>', '成本数据文件')
        .default('data/sample_costs.json'))
        .addOption(new commander_1.Option('-d, --departments <file>', '科室信息文件')
        .default('data/sample_departments.json'))
        .addOption(new commander_1.Option('--dept <id>', '指定科室ID，只分析单个科室（可选）'))
        .addOption(new commander_1.Option('-o, --output <file>', '输出文件路径（可选）'))
        .addOption(new commander_1.Option('-f, --format <format>', '输出格式')
        .choices(['text', 'markdown', 'json'])
        .default('text'))
        .addOption(new commander_1.Option('--no-llm', '禁用LLM报告生成'))
        .addOption(new commander_1.Option('--batch <path>', '批量处理模式：指定包含多个数据集的目录，每个数据集需包含 revenue.json、cost.json、departments.json'))
        .addOption(new commander_1.Option('--batch-output <path>', '批量处理输出目录')
        .default('batch_output'));
    commander_1.program.parse();
    const options = commander_1.program.opts();
    // 批量处理模式
    if (options.batch) {
        try {
            const format = options.format || 'markdown';
            const noLlm = options.noLlm || false;
            const outputDir = options.batchOutput || 'batch_output';
            console.log(chalk_1.default.bold('\n========== 批量处理模式 ==========\n'));
            console.log(chalk_1.default.cyan(`批量数据目录: ${options.batch}`));
            console.log(chalk_1.default.cyan(`输出目录: ${outputDir}`));
            console.log(chalk_1.default.cyan(`输出格式: ${format}`));
            console.log(chalk_1.default.cyan(`LLM 报告: ${noLlm ? '禁用' : '启用'}\n`));
            const { results, summaryReport } = await processBatch(options.batch, outputDir, format, noLlm);
            // 输出汇总报告
            console.log(chalk_1.default.bold('\n========== 批量处理汇总 ==========\n'));
            console.log(summaryReport);
            const successful = results.filter((r) => r.success).length;
            const failed = results.filter((r) => !r.success).length;
            if (failed > 0) {
                console.log(chalk_1.default.yellow(`\n警告: ${failed} 个数据集处理失败\n`));
                process.exit(1);
            }
            else {
                console.log(chalk_1.default.green(`\n批量处理完成! ${successful} 个数据集全部成功\n`));
                process.exit(0);
            }
        }
        catch (error) {
            console.error(chalk_1.default.red(`\n批量处理错误: ${error.message}\n`));
            process.exit(1);
        }
    }
    // 构建文件路径
    const dataDir = options.input;
    let revenueFile = options.revenue;
    let costFile = options.cost;
    let deptFile = options.departments;
    // 如果指定了数据目录，拼接完整路径
    if (dataDir !== DEFAULT_DATA_DIR) {
        revenueFile = path.join(dataDir, path.basename(revenueFile));
        costFile = path.join(dataDir, path.basename(costFile));
        deptFile = path.join(dataDir, path.basename(deptFile));
    }
    // 检查文件是否存在
    const checkFile = (filePath) => {
        if (!fs.existsSync(filePath)) {
            return filePath;
        }
        return null;
    };
    const missingFiles = [];
    const revPath = checkFile(revenueFile);
    if (revPath)
        missingFiles.push(revPath);
    const costPath = checkFile(costFile);
    if (costPath)
        missingFiles.push(costPath);
    const deptPath = checkFile(deptFile);
    if (deptPath)
        missingFiles.push(deptPath);
    if (missingFiles.length > 0) {
        console.error(chalk_1.default.red('\n错误: 数据文件不存在\n'));
        for (const f of missingFiles) {
            console.error(`  - ${f}`);
        }
        console.error(chalk_1.default.yellow('\n请检查文件路径或使用 --input 参数指定数据目录\n'));
        process.exit(1);
    }
    // 验证数据格式和内容
    const validationResult = (0, validators_js_1.validateAllDataFiles)(revenueFile, costFile, deptFile);
    if (!validationResult.valid) {
        console.error((0, validators_js_1.formatValidationErrors)(validationResult));
        process.exit(1);
    }
    try {
        const result = await runPythonAnalysis(revenueFile, costFile, deptFile, {
            dept: options.dept,
            noLlm: options.noLlm,
        });
        if (!result.success) {
            console.error(chalk_1.default.red(`\n分析失败: ${result.error}\n`));
            process.exit(1);
        }
        let output;
        switch (options.format) {
            case 'json':
                output = JSON.stringify(result.data, null, 2);
                break;
            case 'markdown':
                output = formatMarkdown(result.data.departments, result.data.summary);
                break;
            case 'text':
            default:
                output = formatTextTable(result.data.departments, result.data.summary);
                // 如果有 LLM 报告，附加在后面
                if (result.data.dept_reports && result.data.dept_reports.length > 0) {
                    output += chalk_1.default.bold('\n\n========== AI 经营分析 ==========\n');
                    for (const deptReport of result.data.dept_reports) {
                        output += chalk_1.default.bold(`\n【${deptReport.dept_name}】\n`);
                        output += deptReport.report + '\n';
                    }
                }
                break;
        }
        // 输出结果
        if (options.output) {
            fs.writeFileSync(options.output, output, 'utf-8');
            console.log(chalk_1.default.green(`\n报告已保存到: ${options.output}\n`));
        }
        else {
            console.log(output);
        }
        process.exit(0);
    }
    catch (error) {
        console.error(chalk_1.default.red(`\n错误: ${error.message}\n`));
        process.exit(1);
    }
}
main();
