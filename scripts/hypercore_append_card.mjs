#!/usr/bin/env node
import fs from 'node:fs';
import path from 'node:path';
import process from 'node:process';
import { pathToFileURL } from 'node:url';

function arg(name) {
  const index = process.argv.indexOf(name);
  if (index === -1 || index + 1 >= process.argv.length) return null;
  return process.argv[index + 1];
}

const storageDir = arg('--storage-dir');
const nodeModulesDir = arg('--node-modules-dir');
const cardPath = arg('--card');

if (!storageDir || !nodeModulesDir || !cardPath) {
  console.error('usage: hypercore_append_card.mjs --storage-dir <dir> --node-modules-dir <dir> --card <card.json>');
  process.exit(2);
}

const hypercorePath = path.join(nodeModulesDir, 'hypercore', 'index.js');
const { default: Hypercore } = await import(pathToFileURL(hypercorePath).href);

const card = JSON.parse(fs.readFileSync(cardPath, 'utf8'));
const cardId = card.id || `lito-card-${Date.now()}`;
const coreName = cardId;
fs.mkdirSync(storageDir, { recursive: true });

const cardCore = new Hypercore(path.join(storageDir, coreName));
await cardCore.ready();
await cardCore.append(JSON.stringify(card));

const index = {
  type: 'card-index',
  cardId,
  coreName,
  coreKey: Buffer.from(cardCore.key).toString('hex'),
  discoveryKey: Buffer.from(cardCore.discoveryKey).toString('hex'),
  createdAt: card.createdAt || new Date().toISOString(),
  title: card.title || 'Hapa LiTo 3D Asset',
  mediaKind: card.mediaKind || 'model3d',
  mediaType: card.mediaKind || 'model3d',
  mediaLocalPath: card.asset?.localPath || null,
  provider: 'hapa-lito',
  model: card.model?.name || card.hapa?.engine || 'unknown',
  sourceNode: '.hapaLiTo',
  lineage: {
    source: card.source || null,
    taskId: card.hapa?.task_id || null,
    commandId: card.hapa?.command_id || null
  }
};

const libraryCore = new Hypercore(path.join(storageDir, 'card-library'));
await libraryCore.ready();
await libraryCore.append(JSON.stringify(index));

const result = {
  ok: true,
  status: 'appended',
  storage_dir: storageDir,
  card_id: cardId,
  core_name: coreName,
  core_key: Buffer.from(cardCore.key).toString('hex'),
  discovery_key: Buffer.from(cardCore.discoveryKey).toString('hex'),
  core_length: cardCore.length,
  card_library_length: libraryCore.length,
  index
};

await cardCore.close();
await libraryCore.close();
console.log(JSON.stringify(result, null, 2));
