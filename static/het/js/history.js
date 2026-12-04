(function () {
  'use strict';
  const source = document.getElementById('history-data');
  const plot = document.getElementById('history-plot');
  if (!source || !plot) return;
  let history;
  try { history = JSON.parse(source.textContent); } catch (_) { return; }
  if (!Array.isArray(history.annual) || !history.annual.length) return;
  const all = history.annual;
  const first = history.firstYear, last = history.lastYear;
  const slider = document.getElementById('history-year');
  const yearLabel = document.getElementById('year-label');
  const readout = document.getElementById('year-readout');
  const memberLists = Object.fromEntries(['faculty','postdocs','students'].map(key => [key,document.getElementById(`${key}-year-names`)]));
  const personLabels = new Map([...document.querySelectorAll('.directory-row')].map(row => [row.id,row.querySelector('.person-name').textContent.trim()]));
  let memberYear;
  const namespace = 'http://www.w3.org/2000/svg';
  const series = [{key:'faculty', role:'Faculty', label:'Faculty'}, {key:'postdocs', role:'Postdoc', label:'Postdocs'}, {key:'students', role:'Student', label:'PhD students'}];
  let selected = HETPeriods.rangeFor('', first, last), role = '', data = all, year = last, geometry, selectionGroup;
  const node = (tag, attrs = {}, content) => {
    const element = document.createElementNS(namespace, tag);
    for (const [key, value] of Object.entries(attrs)) element.setAttribute(key, String(value));
    if (content !== undefined) element.textContent = content;
    return element;
  };
  const stepPath = (rows, key, x, y) => rows.reduce((path, row, index) => path + (index ? `H${x(row.year)}V${y(row[key])}` : `M${x(row.year)} ${y(row[key])}`), '') + `H${x(rows.at(-1).year + 1)}`;
  function marker(key, x, y, radius = 3) {
    if (key === 'faculty') return node('circle', {cx:x, cy:y, r:radius, class:'marker-faculty'});
    if (key === 'postdocs') return node('rect', {x:x-radius, y:y-radius, width:radius*2, height:radius*2, class:'marker-postdocs'});
    return node('path', {d:`M${x} ${y-radius-1}L${x+radius+1} ${y+radius}H${x-radius-1}Z`, class:'marker-students'});
  }
  function inspect(nextYear) {
    const row = data.find(r => r.year === Number(nextYear));
    if (!row || !geometry) return;
    year = row.year; slider.value = String(year); yearLabel.textContent = String(year);
    const faculty = !row.facultySplitKnown ? `${row.facultyMax} total (emeritus split unavailable)` : row.facultyMax > row.faculty ? `${row.faculty} + ${row.facultyMax - row.faculty} emeritus faculty` : String(row.faculty);
    const text = `Faculty ${faculty} · Postdocs ${row.postdocs} · PhD students ${row.students} · AY ${year}–${String(year + 1).slice(-2)}`;
    if (readout.textContent !== text) readout.textContent = text;
    slider.setAttribute('aria-valuetext', `${year}. ${text}`);
    if (memberYear !== year) {
      memberYear = year;
      for (const key of ['faculty','postdocs','students']) {
        const entries = row.members?.[key] || [];
        const list = memberLists[key]; list.replaceChildren();
        entries.forEach((slug, index) => {
          if (index) list.append(document.createTextNode(', '));
          const link = document.createElement('a');
          link.href = '#' + encodeURIComponent(slug); link.textContent = personLabels.get(slug);
          list.append(link);
        });
        if (!entries.length) list.textContent = 'None recorded';
      }
    }
    selectionGroup.replaceChildren();
    const x = geometry.x(year + 0.5);
    selectionGroup.append(node('line', {x1:x, x2:x, y1:geometry.top, y2:geometry.bottom, class:'chart-cursor'}));
    for (const item of series) selectionGroup.append(marker(item.key, x, geometry.y(item.key === 'faculty' && !row.facultySplitKnown ? row.facultyMax : row[item.key]), 4));
  }
  function draw() {
    if (selected.value === 'undated') return;
    const maximum = Math.max(4, 2 * Math.ceil((Math.max(...data.flatMap(r => [r.facultyMax ?? r.faculty, r.postdocs, r.students])) + 1) / 2));
    document.getElementById('chart-scale-note').textContent = `Vertical scale: 0–${maximum} people · adjusts to the selected period`;
    const width = Math.max(260, Math.round(plot.clientWidth));
    const height = width < 550 ? 290 : 318;
    const left = 34, right = 16, top = 31, bottom = height - 36;
    const x = value => left + (value - selected.start) / (selected.end - selected.start + 1) * (width - left - right);
    const y = value => bottom - value / maximum * (bottom - top);
    geometry = {x,y,top,bottom};
    const svg = node('svg', {viewBox:`0 0 ${width} ${height}`, width, height, role:'img', 'aria-labelledby':'history-svg-title history-svg-description'});
    svg.append(node('title', {id:'history-svg-title'}, `Recorded group composition, ${selected.label}`));
    svg.append(node('desc', {id:'history-svg-description'}, `Vertical scale is 0 to ${maximum} people and adjusts to the selected period. Faculty are the thick solid line with circles, postdocs are dashed with squares, and PhD students are dash-dot with triangles. The solid blue line counts faculty excluding emeriti; the pale-blue addition shows emeritus faculty. Dotted blue shows the total including emeriti; the historical split is omitted where retirement dates are unresolved. The faculty name list includes everyone represented by the solid line and shaded extension. Exact annual values are in the data table below.`));
    if (selected.start < 2005) {
      svg.append(node('rect', {x:left, y:top, width:x(Math.min(2005,selected.end+1))-left, height:bottom-top, class:'chart-early'}));
      svg.append(node('text', {x:left+8, y:18, class:'chart-early-label'}, width < 500 ? 'Early records incomplete' : 'Records before 2005 are incomplete'));
    }
    const tickStep = maximum > 20 ? 4 : 2;
    for (let value=0;value<=maximum;value+=tickStep) {
      svg.append(node('line',{x1:left,x2:width-right,y1:y(value),y2:y(value),class:value===0?'chart-baseline':'chart-grid'}));
      svg.append(node('text',{x:left-10,y:y(value)+4,'text-anchor':'end',class:'chart-tick'},value));
    }
    const span=selected.end-selected.start;
    const cadence=span>40?10:span>15?5:span>7?2:1;
    const ticks = [selected.start];
    for(let value=Math.ceil(selected.start/cadence)*cadence;value<selected.end;value+=cadence) {
      if(x(value)-x(ticks.at(-1))>(width<500?48:58) && x(selected.end)-x(value)>45) ticks.push(value);
    }
    if(x(selected.end)-x(ticks.at(-1))>40) ticks.push(selected.end);
    for(const value of ticks) svg.append(node('text',{x:x(value+0.5),y:height-9,'text-anchor':'middle',class:'chart-tick'},value));
    // The shaded addition represents emeritus faculty only.
    const band=node('g', {class:'faculty-band', opacity:role && role!=='Faculty'?0.4:1});
    for (const row of data) if(row.facultySplitKnown && row.facultyMax>row.faculty) band.append(node('rect',{x:x(row.year),y:y(row.facultyMax),width:x(row.year+1)-x(row.year)+0.1,height:y(row.faculty)-y(row.facultyMax)}));
    svg.append(band);
    for(const item of [series[2],series[1],series[0]]) {
      const group=node('g', {'data-series':item.role,opacity:role && role!==item.role?0.3:1});
      if (item.key === 'faculty') {
        group.append(node('path', {d:stepPath(data, 'facultyMax', x, y), class:'series-faculty-total'}));
        let segment = [];
        const flush = () => {
          if (!segment.length) return;
          const known = segment[0].facultySplitKnown;
          if (known) group.append(node('path', {d:stepPath(segment, 'faculty', x, y), class:'series-faculty'}));
          segment = [];
        };
        for (const row of data) {
          if (segment.length && row.facultySplitKnown !== segment[0].facultySplitKnown) flush();
          segment.push(row);
        }
        flush();
      } else group.append(node('path',{d:stepPath(data,item.key,x,y),class:`series-${item.key}`}));
      const markerEvery=Math.max(1, Math.round(data.length/(width<550?8:15)));
      for(const [index,row] of data.entries()) if(index%markerEvery===series.indexOf(item)%markerEvery) group.append(marker(item.key,x(row.year+0.5),y(item.key === 'faculty' && !row.facultySplitKnown ? row.facultyMax : row[item.key]),width<550?2.5:3));
      svg.append(group);
    }
    selectionGroup=node('g',{'aria-hidden':'true'}); svg.append(selectionGroup);
    const surface=node('rect',{x:left,y:top,width:width-left-right,height:bottom-top,fill:'transparent',class:'chart-hit-area'});
    const locate=event=>{
      const bounds=svg.getBoundingClientRect();
      const relative=(event.clientX-bounds.left)*width/bounds.width;
      const value=Math.max(selected.start,Math.min(selected.end,Math.floor(selected.start+(relative-left)/(width-left-right)*(selected.end-selected.start+1))));
      inspect(value);
    };
    surface.addEventListener('pointermove', event=>{if(event.pointerType!=='touch')locate(event);});
    surface.addEventListener('pointerdown',locate);
    svg.append(surface); plot.replaceChildren(svg);
    inspect(Math.max(selected.start,Math.min(year,selected.end)));
  }
  function update(detail) {
    selected=HETPeriods.rangeFor(detail.period || '',first,last); role=detail.role || '';
    data=all.filter(row=>row.year>=selected.start&&row.year<=selected.end);
    document.getElementById('chart-period').textContent=selected.label;
    const undated=selected.value==='undated';
    document.getElementById('chart-body').hidden=undated;
    document.getElementById('chart-empty').hidden=!undated;
    for(const row of document.querySelectorAll('#history-data-rows tr'))row.hidden=undated||Number(row.dataset.year)<selected.start||Number(row.dataset.year)>selected.end;
    for(const item of document.querySelectorAll('[data-legend]'))item.classList.toggle('legend-muted',!!role&&role!==item.dataset.legend);
    slider.min=String(selected.start);slider.max=String(selected.end);
    draw();
  }
  document.addEventListener('het:period-change',event=>update(event.detail));
  slider.addEventListener('input',()=>inspect(Number(slider.value)));
  let resizeFrame;
  const observer=new ResizeObserver(()=>{cancelAnimationFrame(resizeFrame);resizeFrame=requestAnimationFrame(draw);});observer.observe(plot);
  update({period:'',role:''});
})();
