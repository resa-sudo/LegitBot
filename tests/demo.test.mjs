import test from 'node:test';
import assert from 'node:assert/strict';
import {initialState,transition,counts,zones} from '../site/demo.mjs';
test('all 13 zones complete without authenticity claim',()=>{
 let state=initialState();for(let i=0;i<13;i++)state=transition(state,'accept');
 assert.equal(state.review,true);assert.deepEqual(counts(state),{received:13,unavailable:0});
});
test('fixed insoles and absent box yield ten received and three unavailable',()=>{
 let state=initialState();for(let i=0;i<7;i++)state=transition(state,'accept');
 state=transition(state,'fixed');assert.equal(state.index,7);
 state=transition(state,'accept');assert.equal(state.index,10);
 state=transition(state,'back');assert.equal(state.index,7);
 for(let i=0;i<3;i++)state=transition(state,'accept');
 state=transition(state,'no_box');assert.equal(state.review,true);
 assert.deepEqual(counts(state),{received:10,unavailable:3});
 const records={...state.records};state=transition(state,'retake');state=transition(state,'accept');
 assert.deepEqual(state.records,records);assert.equal(state.review,true);
});
test('reject and invalid actions preserve step and records; reset clears',()=>{
 const original=initialState();const rejected=transition(original,'reject');
 assert.equal(rejected.index,0);assert.deepEqual(rejected.records,{});assert.ok(rejected.feedback);
 assert.deepEqual(transition(original,'no_box'),original);
 assert.deepEqual(transition(original,'fixed'),original);
 assert.deepEqual(transition(rejected,'reset'),original);
 assert.equal(zones.length,13);assert.equal(new Set(zones.map(z=>z.id)).size,13);
});
