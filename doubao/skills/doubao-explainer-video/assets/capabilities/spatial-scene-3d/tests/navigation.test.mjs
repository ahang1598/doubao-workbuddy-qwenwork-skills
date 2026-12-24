import test from 'node:test';
import assert from 'node:assert/strict';
import {createNavigator} from '../src/navigation.js';

const bounds={minX:-5,maxX:5,minZ:-5,maxZ:5};
const points=[{id:'a',x:-3,z:3,yaw:0},{id:'b',x:-3,z:-3,yaw:1},{id:'c',x:3,z:-3,yaw:2},{id:'d',x:3,z:3,yaw:3}];
test('routes avoid actual obstacles and all four stops complete without cutting corners',()=>{
  const nav=createNavigator({bounds,colliders:[{minX:-1,maxX:1,minZ:-2,maxZ:2}],points,spawn:points[0],speed:3,dwellSec:0});
  assert(nav.routeChecks().every(r=>r.reachable&&r.segmentsVerified));nav.setTour(true);
  for(let i=0;i<3000&&nav.state.completedStops<4;i++){nav.tickTour(1/60);assert(nav.canStand(nav.state.x,nav.state.z));}
  assert.equal(nav.state.completedStops,4);assert.equal(nav.state.routeFailures,0);assert.equal(nav.state.collisionCount,0);
});
test('long movement cannot tunnel through a thin wall and can slide along it',()=>{
  const nav=createNavigator({bounds,colliders:[{minX:-.03,maxX:.03,minZ:-5,maxZ:5}],spawn:{x:-3,z:0}});
  nav.move(10,0);assert(nav.state.x<-.25);assert(nav.state.collisionCount>0);const z=nav.state.z;nav.move(1,2);assert(nav.state.z>z);assert(nav.canStand(nav.state.x,nav.state.z));assert.equal(nav.route(nav.state,{x:3,z:0}),null);
});
test('navigation follows a differently sized layout rather than a fixed house',()=>{
  const nav=createNavigator({bounds:{minX:20,maxX:42,minZ:5,maxZ:13},spawn:{x:21,z:6},points:[{id:'entry',x:21,z:6},{id:'end',x:40,z:11}],gridStep:.5});
  assert(nav.routeChecks().every(r=>r.reachable));nav.move(-100,-100);assert(nav.state.x>=20.25&&nav.state.z>=5.25);
});
test('invalid viewpoints, non-finite movement, and invalid time cannot silently pass',()=>{
  assert.throws(()=>createNavigator({bounds,spawn:{x:8,z:0}}),/spawn/);
  assert.throws(()=>createNavigator({bounds,spawn:{x:0,z:0},points:[{id:'x',x:0,z:0},{id:'x',x:1,z:1}]}),/unique/);
  const n=createNavigator({bounds,spawn:{x:0,z:0}});assert.throws(()=>n.move(NaN,1));assert.throws(()=>n.tickTour(1));assert.throws(()=>n.teleport({x:100,z:100}));
});
