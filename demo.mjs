import { zones } from './zones.mjs';
export { zones };
export function initialState(){return {index:0,records:{},fixed:false,review:false,retaking:false,feedback:''};}
const hiddenZones=new Set(['INSOLES_BOTTOM','UNDER_INSOLE']);
export function counts(state){return {received:Object.values(state.records).filter(x=>x==='received').length,unavailable:Object.values(state.records).filter(x=>x==='unavailable').length};}
export function transition(previous,action){
  if(action==='reset')return initialState();
  const state={...previous,records:{...previous.records},feedback:''};
  if(action==='retake'&&state.review)return {...state,index:0,review:false,retaking:true};
  if(state.review)return state;
  const zone=zones[state.index];
  if(action==='reject')return {...state,feedback:'Условное фото размыто. Держите камеру неподвижно, добавьте света и повторите снимок. Шаг сохранён.'};
  if(action==='fixed'&&zone.id==='INSOLES_TOP'){
    state.fixed=true;
    for(const id of hiddenZones)state.records[id]='unavailable';
    return {...state,feedback:'Не применяйте силу. Сделайте фото верха стелек внутри обуви. Два скрытых ракурса отмечены как недоступные.'};
  }
  if(action==='back'){
    if(state.retaking)return {...state,review:true,retaking:false};
    let index=state.index-1;
    while(index>=0&&state.fixed&&hiddenZones.has(zones[index].id))index--;
    return {...state,index:Math.max(0,index)};
  }
  if(action!=='accept'&&!(action==='no_box'&&zone.id==='BOX_LABEL'))return state;
  state.records[zone.id]=action==='no_box'?'unavailable':'received';
  if(state.retaking)return {...state,review:true,retaking:false};
  let index=state.index+1;
  while(index<zones.length&&state.fixed&&hiddenZones.has(zones[index].id))index++;
  return {...state,index:Math.min(index,zones.length-1),review:index===zones.length};
}
