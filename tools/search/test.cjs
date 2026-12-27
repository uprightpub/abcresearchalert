const test=require("node:test");
const assert=require("node:assert/strict");
const {search,normalize}=require("./article-search.js");
const rows=[
  {id:"1",title:"Financial Health of Bangladesh’s Banks",authors:["Md. Shahinoor Rahman"],keywords:["Solvency"],abstract:"Comparative analysis of profitability",doi:"10.18034/ra.v13i1.677",year:2025,date:"2025/04/30"},
  {id:"2",title:"Social Media Marketing",authors:["Md. Shelim Miah"],keywords:["Consumer Behavior"],abstract:"Online purchasing in Bangladesh",doi:"10.18034/ra.v12i2.669",year:2024,date:"2024/09/01"},
  {id:"3",title:"Études sur le marché",authors:["A. Test"],keywords:[],abstract:"Bank performance",doi:"",year:2023,date:"2023/03/01"}
];
const ids=(...args)=>search(rows,...args).map(x=>x.id);
test("matches case, punctuation, accents, multi-field tokens and abstract",()=>{
 assert.deepEqual(ids("FINANCIAL HEALTH"),["1"]);
 assert.deepEqual(ids("Rahman solvency"),["1"]);
 assert.deepEqual(ids("profitability"),["1"]);
 assert.deepEqual(ids("Études"),["3"]);
 assert.equal(normalize("Bangladesh’s"),"bangladesh s");
 assert.deepEqual(ids("10.18034/ra.v13i1.677"),["1"]);
 assert.deepEqual(ids("not present"),[]);
});
test("filters year and sorts without losing search criteria",()=>{
 assert.deepEqual(ids("Bangladesh","2024"),["2"]);
 assert.deepEqual(ids("Bangladesh","2023"),[]);
 assert.deepEqual(ids("","","newest"),["1","2","3"]);
 assert.deepEqual(ids("","","oldest"),["3","2","1"]);
});
