import {zones,initialState,transition,counts} from './demo.mjs';
let state=initialState();
const $=id=>document.getElementById(id);
const actions={accept:'accept',reject:'reject',back:'back',reset:'reset',retake:'retake'};
for(const [id,action]of Object.entries(actions))$(id).addEventListener('click',()=>update(action));
$('unavailable').addEventListener('click',()=>update(zones[state.index].id==='BOX_LABEL'?'no_box':'fixed'));
function update(action){state=transition(state,action);render();if(state.review||action==='reset'||action==='retake'){$(state.review?'result':'zone-title').setAttribute('tabindex','-1');$(state.review?'result':'zone-title').focus({preventScroll:true});}}
function render(){
  const zone=zones[state.index], tally=counts(state);
  $('zone-list').replaceChildren(...zones.map((item,index)=>{
    const li=document.createElement('li');li.className=state.records[item.id]||'';
    if(index===state.index&&!state.review){li.classList.add('active');li.setAttribute('aria-current','step');}
    const title=document.createElement('span');title.textContent=item.title;
    const status=document.createElement('span');status.className='state';status.textContent=state.records[item.id]==='received'?'Получено':state.records[item.id]==='unavailable'?'Недоступно':'';
    li.append(title,status);return li;
  }));
  $('step-label').textContent=state.review?'Сбор завершён':`Фото ${state.index+1} из ${zones.length}`;
  $('count-label').textContent=`${tally.received} получено`;
  $('progress').value=tally.received+tally.unavailable;
  $('zone-title').textContent=zone.title;$('instruction').textContent=zone.instruction;
  $('purpose').textContent='Зачем: '+zone.purpose;
  $('feedback').textContent=state.feedback;$('feedback').className=state.feedback.startsWith('Не применяйте')?'good':'';
  $('step-view').hidden=state.review;$('demo-actions').hidden=state.review;$('result').hidden=!state.review;
  $('result-counts').textContent=`Получено: ${tally.received}. Недоступно: ${tally.unavailable}. Пропущено: ${zones.length-tally.received-tally.unavailable}.`;
  const optional=zone.id==='BOX_LABEL'||zone.id==='INSOLES_TOP';$('unavailable').hidden=!optional;
  $('unavailable').textContent=zone.id==='BOX_LABEL'?'У меня нет коробки':'Стельки не снимаются';
  $('unavailable').disabled=zone.id==='INSOLES_TOP'&&state.fixed;
  $('back').disabled=state.review||state.index===0&&!state.retaking;
}
render();
