"use strict";
/**
 * 数据验证模块
 * 提供 JSON 结构验证、字段验证、值范围验证等功能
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
exports.validateDepartmentsFile = validateDepartmentsFile;
exports.validateRevenueFile = validateRevenueFile;
exports.validateCostsFile = validateCostsFile;
exports.formatValidationErrors = formatValidationErrors;
exports.validateAllDataFiles = validateAllDataFiles;
const fs = __importStar(require("fs"));
const chalk_1 = __importDefault(require("chalk"));
/**
 * 读取并解析 JSON 文件
 */
function readJsonFile(filePath) {
    try {
        const content = fs.readFileSync(filePath, 'utf-8');
        const data = JSON.parse(content);
        return { data, error: null };
    }
    catch (e) {
        const err = e;
        if (err.message.includes('Unexpected')) {
            return { data: null, error: `JSON 格式错误，请检查文件 ${filePath} 的语法` };
        }
        return { data: null, error: `读取文件失败: ${err.message}` };
    }
}
/**
 * 验证是否为非空数组
 */
function isNonEmptyArray(data, filePath) {
    const errors = [];
    if (!Array.isArray(data)) {
        errors.push({
            file: filePath,
            message: `数据格式错误: 期望数组类型，但得到 ${typeof data}`,
        });
        return { valid: false, errors };
    }
    if (data.length === 0) {
        errors.push({
            file: filePath,
            message: '数据为空数组，请提供至少一条记录',
        });
        return { valid: false, errors };
    }
    return { valid: true, errors: [] };
}
/**
 * 验证科室数据结构
 */
function validateDepartmentRecord(record, index, filePath) {
    const errors = [];
    const requiredFields = ['dept_id', 'name', 'beds', 'staff_count'];
    // 检查必需字段
    for (const field of requiredFields) {
        if (!(field in record) || record[field] === undefined || record[field] === null) {
            errors.push({
                file: filePath,
                field,
                value: record[field],
                message: `第 ${index + 1} 条记录缺少必需字段: ${field}`,
            });
        }
    }
    // 如果已有缺失字段，跳过值验证
    if (errors.length > 0)
        return errors;
    // 验证 dept_id 类型
    if (typeof record.dept_id !== 'string' || record.dept_id.trim() === '') {
        errors.push({
            file: filePath,
            field: 'dept_id',
            value: record.dept_id,
            message: `第 ${index + 1} 条记录: dept_id 必须为非空字符串`,
        });
    }
    // 验证 name 类型
    if (typeof record.name !== 'string' || record.name.trim() === '') {
        errors.push({
            file: filePath,
            field: 'name',
            value: record.name,
            message: `第 ${index + 1} 条记录: name 必须为非空字符串`,
        });
    }
    // 验证 beds 值范围
    if (typeof record.beds !== 'number' || record.beds < 0) {
        errors.push({
            file: filePath,
            field: 'beds',
            value: record.beds,
            message: `第 ${index + 1} 条记录: beds 必须为非负数字，当前值为 ${record.beds}`,
        });
    }
    // 验证 staff_count 值范围
    if (typeof record.staff_count !== 'number' || record.staff_count < 0) {
        errors.push({
            file: filePath,
            field: 'staff_count',
            value: record.staff_count,
            message: `第 ${index + 1} 条记录: staff_count 必须为非负数字，当前值为 ${record.staff_count}`,
        });
    }
    // 检查是否有未知的字段（警告）
    const knownFields = ['dept_id', 'name', 'beds', 'staff_count', 'category'];
    const unknownFields = Object.keys(record).filter((key) => !knownFields.includes(key));
    if (unknownFields.length > 0) {
        console.warn(chalk_1.default.yellow(`警告: 第 ${index + 1} 条记录包含未知字段: ${unknownFields.join(', ')}`));
    }
    return errors;
}
/**
 * 验证收入/成本记录结构
 */
function validateRevenueCostRecord(record, index, filePath) {
    const errors = [];
    const requiredFields = ['record_id', 'dept_id', 'category', 'amount', 'date'];
    // 检查必需字段
    for (const field of requiredFields) {
        if (!(field in record) || record[field] === undefined || record[field] === null) {
            errors.push({
                file: filePath,
                field,
                value: record[field],
                message: `第 ${index + 1} 条记录缺少必需字段: ${field}`,
            });
        }
    }
    // 如果已有缺失字段，跳过值验证
    if (errors.length > 0)
        return errors;
    // 验证 record_id 类型
    if (typeof record.record_id !== 'string' || record.record_id.trim() === '') {
        errors.push({
            file: filePath,
            field: 'record_id',
            value: record.record_id,
            message: `第 ${index + 1} 条记录: record_id 必须为非空字符串`,
        });
    }
    // 验证 dept_id 类型
    if (typeof record.dept_id !== 'string' || record.dept_id.trim() === '') {
        errors.push({
            file: filePath,
            field: 'dept_id',
            value: record.dept_id,
            message: `第 ${index + 1} 条记录: dept_id 必须为非空字符串`,
        });
    }
    // 验证 category 类型
    if (typeof record.category !== 'string' || record.category.trim() === '') {
        errors.push({
            file: filePath,
            field: 'category',
            value: record.category,
            message: `第 ${index + 1} 条记录: category 必须为非空字符串`,
        });
    }
    // 验证 amount 值范围（不能为负）
    if (typeof record.amount !== 'number') {
        errors.push({
            file: filePath,
            field: 'amount',
            value: record.amount,
            message: `第 ${index + 1} 条记录: amount 必须为数字类型，当前值为 ${record.amount}`,
        });
    }
    else if (record.amount < 0) {
        errors.push({
            file: filePath,
            field: 'amount',
            value: record.amount,
            message: `第 ${index + 1} 条记录: amount 不能为负数，当前值为 ${record.amount}`,
        });
    }
    // 验证 date 格式
    if (typeof record.date !== 'string' || !/^\d{4}-\d{2}$/.test(record.date)) {
        errors.push({
            file: filePath,
            field: 'date',
            value: record.date,
            message: `第 ${index + 1} 条记录: date 格式应为 YYYY-MM，当前值为 ${record.date}`,
        });
    }
    // 检查是否有未知的字段（警告）
    const knownFields = ['record_id', 'dept_id', 'category', 'amount', 'date'];
    const unknownFields = Object.keys(record).filter((key) => !knownFields.includes(key));
    if (unknownFields.length > 0) {
        console.warn(chalk_1.default.yellow(`警告: 第 ${index + 1} 条记录包含未知字段: ${unknownFields.join(', ')}`));
    }
    return errors;
}
/**
 * 验证科室数据文件
 */
function validateDepartmentsFile(filePath) {
    const errors = [];
    // 读取并解析 JSON
    const { data, error } = readJsonFile(filePath);
    if (error) {
        errors.push({ file: filePath, message: error });
        return { valid: false, errors };
    }
    // 验证是否为非空数组
    const arrayCheck = isNonEmptyArray(data, filePath);
    if (!arrayCheck.valid) {
        return arrayCheck;
    }
    // 验证每条记录
    for (let i = 0; i < data.length; i++) {
        const recordErrors = validateDepartmentRecord(data[i], i, filePath);
        errors.push(...recordErrors);
    }
    return { valid: errors.length === 0, errors };
}
/**
 * 验证收入数据文件
 */
function validateRevenueFile(filePath) {
    const errors = [];
    // 读取并解析 JSON
    const { data, error } = readJsonFile(filePath);
    if (error) {
        errors.push({ file: filePath, message: error });
        return { valid: false, errors };
    }
    // 验证是否为非空数组
    const arrayCheck = isNonEmptyArray(data, filePath);
    if (!arrayCheck.valid) {
        return arrayCheck;
    }
    // 验证每条记录
    for (let i = 0; i < data.length; i++) {
        const recordErrors = validateRevenueCostRecord(data[i], i, filePath);
        errors.push(...recordErrors);
    }
    return { valid: errors.length === 0, errors };
}
/**
 * 验证成本数据文件
 */
function validateCostsFile(filePath) {
    const errors = [];
    // 读取并解析 JSON
    const { data, error } = readJsonFile(filePath);
    if (error) {
        errors.push({ file: filePath, message: error });
        return { valid: false, errors };
    }
    // 验证是否为非空数组
    const arrayCheck = isNonEmptyArray(data, filePath);
    if (!arrayCheck.valid) {
        return arrayCheck;
    }
    // 验证每条记录
    for (let i = 0; i < data.length; i++) {
        const recordErrors = validateRevenueCostRecord(data[i], i, filePath);
        errors.push(...recordErrors);
    }
    return { valid: errors.length === 0, errors };
}
/**
 * 格式化并输出验证错误
 */
function formatValidationErrors(result) {
    const lines = [];
    lines.push(chalk_1.default.red('\n========== 数据验证失败 ==========\n'));
    for (const error of result.errors) {
        lines.push(chalk_1.default.red(`文件: ${error.file}`));
        if (error.field) {
            lines.push(chalk_1.default.yellow(`  字段: ${error.field}`));
        }
        if (error.value !== undefined) {
            lines.push(chalk_1.default.yellow(`  当前值: ${JSON.stringify(error.value)}`));
        }
        lines.push(chalk_1.default.white(`  原因: ${error.message}`));
        lines.push(''); // 空行分隔
    }
    lines.push(chalk_1.default.cyan('请修复上述问题后重新运行。'));
    return lines.join('\n');
}
/**
 * 验证所有数据文件
 */
function validateAllDataFiles(revenueFile, costsFile, departmentsFile) {
    const allErrors = [];
    // 验证科室文件
    const deptResult = validateDepartmentsFile(departmentsFile);
    allErrors.push(...deptResult.errors);
    // 验证收入文件
    const revenueResult = validateRevenueFile(revenueFile);
    allErrors.push(...revenueResult.errors);
    // 验证成本文件
    const costsResult = validateCostsFile(costsFile);
    allErrors.push(...costsResult.errors);
    return { valid: allErrors.length === 0, errors: allErrors };
}
