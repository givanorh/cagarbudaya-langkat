import { test } from 'node:test';
import assert from 'node:assert/strict';
import { BufferGeometry, Float32BufferAttribute, Group, Mesh } from 'three';
import { conformRoads } from '../web3d/roads.js';

function mesh(name, points, indices) {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(points.flat(), 3));
  geometry.setIndex(indices);
  const obj = new Mesh(geometry);
  obj.name = name;
  return obj;
}

function check(geometry, height, expectedArea) {
  const { position: p, normal, uv } = geometry.attributes;
  for (const attribute of [p, normal, uv]) assert.ok(attribute.array.every(Number.isFinite));
  let area = 0;
  const indices = geometry.index.array;
  for (let i = 0; i < indices.length; i += 3) {
    const [a, b, c] = indices.subarray(i, i + 3);
    const size = (p.getZ(b) - p.getZ(a)) * (p.getX(c) - p.getX(a))
               - (p.getX(b) - p.getX(a)) * (p.getZ(c) - p.getZ(a));
    assert.ok(size > 0);
    area += size / 2;
    const x = (p.getX(a) + p.getX(b) + p.getX(c)) / 3;
    const y = (p.getY(a) + p.getY(b) + p.getY(c)) / 3;
    assert.ok(Math.abs(y - height(x) - 0.05) < 1e-5);
  }
  assert.ok(Math.abs(area - expectedArea) < 1e-5);
}

test('Simpang pada permukaan glTF berbeda skala hanya digambar sekali', () => {
  const root = new Group();
  const land = mesh('Medan', [[-1,0,-1],[1,0,-1],[1,0,1],[-1,0,1]], [0,1,2,0,2,3]);
  land.scale.setScalar(20);
  land.position.y = 0.116;
  const road = mesh('Jalan_laterite', [
    [-2,0,-0.5],[2,0,-0.5],[2,0,0.5],[-2,0,0.5],
    [-0.5,0,-2],[0.5,0,-2],[0.5,0,2],[-0.5,0,2],
  ], [0,1,2,0,2,3,4,6,5,4,7,6]);
  road.scale.setScalar(2);
  road.position.set(3, 0.098, 1);
  root.add(land, road);
  conformRoads(root);
  assert.equal(land.position.y, 0);
  check(road.geometry, () => 0, 2 * 8 * 2 - 2 * 2);
  const first = road.geometry;
  conformRoads(root);
  assert.equal(road.geometry, first);
});

test('Jalan melewati punggung medan meski keempat ujungnya di dataran', () => {
  const root = new Group();
  const land = mesh('Medan', [
    [-2,0,-2],[0,1,-2],[2,0,-2],[-2,0,2],[0,1,2],[2,0,2],
  ], [0,3,4,0,4,1,1,4,5,1,5,2]);
  const road = mesh('Jalan_laterite', [[-2,0,-1],[2,0,-1],[2,0,1],[-2,0,1]], [0,1,2,0,2,3]);
  root.add(land, road);
  conformRoads(root);
  check(road.geometry, x => 1 - Math.abs(x) / 2, 8);
});
