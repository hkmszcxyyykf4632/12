import {esc} from './ui.mjs';

export function recommendationExplanation(candidate){
 const explanation=candidate.explanation;
 if(candidate.domain!=='football')return `<details><summary>入选依据与风险</summary><ul>${(candidate.reasons||[]).map(text=>`<li>${esc(text)}</li>`).join('')}</ul>${(candidate.summary||[]).slice(1).map(text=>`<p>${esc(text)}</p>`).join('')}</details>`;
 const provider=explanation?.provider||candidate.receipt?.provider||'来源未保存';
 const source=explanation?.usesOfficialBackup?'香港赛马会（备用盘口）':explanation?.matchesRequiredProvider?'澳门彩票有限公司':`${provider}（非澳门盘的历史记录）`;
 const sections=Array.isArray(explanation?.sections)?explanation.sections:[];
 const original=Array.isArray(explanation?.originalDetails)?explanation.originalDetails:[];
 return `<p class="note"><strong>盘口来源：${esc(source)}</strong></p><details><summary>为什么这样选 · 依据与风险</summary>${sections.length?sections.map(item=>`<p><strong>${esc(item.title)}：</strong>${esc(item.text)}</p>`).join(''):'<p>原推荐没有保存清楚的选边解释；原文保留在下方。</p>'}${explanation?.form?`<p><strong>当时的球队近况：</strong>${esc(explanation.form)}</p>`:''}<details><summary>查看当时保存的分析原文与筛选记录</summary>${original.map(item=>`<p><strong>${esc(item.title)}：</strong>${esc(item.text)}</p>`).join('')}<ul>${(candidate.reasons||[]).map(text=>`<li>${esc(text)}</li>`).join('')}</ul>${(candidate.summary||[]).map(text=>`<p>${esc(text)}</p>`).join('')}</details><p class="note">说明仅依据原赛前记录整理；没有补写当时未知的原因。原推荐和成绩保持不变。</p></details>`;
}
