import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {InspectorModel,toPortrait,mapLandscape,sobel,heatColor} from '../dist/inference.js';
const root=new URL('../',import.meta.url);
const model=new InspectorModel(JSON.parse(await readFile(new URL('dist/assets/model.json',root),'utf8')));
const fixtures=JSON.parse(await readFile(new URL('tests/fixtures.json',root),'utf8'));
let maxProbabilityError=0,maxMapError=0;
for(const example of fixtures){
 const r=model.infer(example.pixels);
 for(let i=0;i<5;i++)maxProbabilityError=Math.max(maxProbabilityError,Math.abs(r.probabilities[i]-example.expected[i]));
 for(let i=0;i<960;i++)maxMapError=Math.max(maxMapError,Math.abs(r.cam[i]-example.cam[i]));
 assert.equal(r.predicted,example.expected.indexOf(Math.max(...example.expected)));
 assert.equal(r.score>=.58,(1-example.expected[0])>=.58);
 const landscape=mapLandscape(Float32Array.from(example.pixels));
 assert.deepEqual([...toPortrait(landscape,40,24)],example.pixels);
 assert.equal(r.cam.length,960);
}
assert.ok(maxProbabilityError<1e-4,`Probability difference ${maxProbabilityError}`);
assert.ok(maxMapError<1e-4,`Grad-CAM difference ${maxMapError}`);
assert.throws(()=>model.infer([0]),/40×24/);
assert.deepEqual([...sobel(new Uint8Array(25).fill(20),5,5)],Array(25).fill(0));
assert.deepEqual(heatColor(0),[9,17,63]);assert.deepEqual(heatColor(1),[182,32,25]);
console.log(`PASS ${fixtures.length} real held-out crops: max probability error=${maxProbabilityError.toExponential(2)}, max Grad-CAM error=${maxMapError.toExponential(2)}`);
console.log('PASS orientation roundtrip, fixed-threshold decisions, constant-image edge control and color scale');
