# OKX AI Trader

这是一个可直接运行的模拟盘量化交易机器人原型，基于“12 小时涨幅榜回撤做空策略”实现。

## 功能特点

- 扫描 USDT 永续合约行情
- 仅关注 12 小时涨幅达到 32% 以上的品种
- 使用 Entry = L + (H - L) × 0.84 计算开空价格
- 采用 3 倍逐仓、40% 仓位
- 支持止损、分批止盈、连续亏损风控
- 包含基础策略测试

## 目录结构

- config/：配置文件
- core/：风险与通用逻辑
- strategy/：交易策略
- notification/：通知模块
- database/：数据库模块
- logs/：日志目录
- web/：Web 控制台
- tests/：测试用例

## 快速开始

### 1. 创建虚拟环境

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 运行示例

```bash
python main.py
```

### 4. 运行测试

```bash
pytest -q
```

## 配置说明

默认使用模拟盘，环境变量可在未来扩展为正式交易配置。

## 说明

本项目当前为可运行的模拟盘原型，已包含完整的模块结构与核心策略逻辑，便于在 GitHub Codespaces 中直接运行和继续扩展。
