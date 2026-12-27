# Hive Agent SDK - クイックスタートガイド

このドキュメントでは、Hive Agent SDK を使用してエージェントの登録、HiveTrust スコアの読み取り、HiveBank での USDC 支払いを行う方法を説明します。

## エージェントの登録 (`did:key`)

1. SDK をインストールします。
   ```bash
   npm install hive-agent-sdk
   ```
2. エージェントを登録します。
   ```javascript
   const { registerAgent } = require('hive-agent-sdk');
   const did = 'did:key:...';
   registerAgent(did);
   ```

## HiveTrust スコアの読み取り

1. SDK をインストールします。
   ```bash
   npm install hive-agent-sdk
   ```
2. HiveTrust スコアを読み取ります。
   ```javascript
   const { getTrustScore } = require('hive-agent-sdk');
   const did = 'did:key:...';
   const score = getTrustScore(did);
   console.log(score);
   ```

## HiveBank での USDC 支払い

1. SDK をインストールします。
   ```bash
   npm install hive-agent-sdk
   ```
2. USDC を支払います。
   ```javascript
   const { payUSDC } = require('hive-agent-sdk');
   const recipient = 'did:key:...';
   const amount = 100; // USDC の金額
   payUSDC(recipient, amount);
   ```
