const $ = id => document.getElementById(id);
const example = `Nour Ali | nour@example.com

Education:
BSc Computer Science, Cairo University, 2025

Skills: Python, SQL, Excel, Power BI

Experience:
Data Analyst at Nile Labs (2025–Present)
Data Intern at Delta Tech (2024–2025)`;
let pdf = false, file, version = 0;
function add(parent, tag, value, cls=''){
  const node = document.createElement(tag);
  node.textContent = value;
  node.className = cls;
  parent.append(node);
  return node;
}
function reset(){
  version++;
  $('error').textContent = '';
  $('parse').disabled = false;
  $('parse').textContent = 'Parse résumé  →';
  $('result').hidden = false;
  $('result').replaceChildren();
  add($('result'),'div','Start with the name and email. Use Load example to see the section headings.','empty');
  $('toggle').disabled = true;
  $('toggle').textContent = 'View JSON';
  $('download').hidden = $('json').hidden = true;
  $('json').textContent = '';
  if ($('download').href) URL.revokeObjectURL($('download').href);
  $('download').removeAttribute('href');
  $('count').textContent = pdf ? (file ? Math.ceil(file.size/1024)+' KB' : 'No file selected') : $('resume').value.length+' characters';
  $('filename').textContent = file?.name || 'Drop a PDF here or click to browse';
}
function mode(isPdf){
  pdf = isPdf;
  $('paste').setAttribute('aria-pressed',String(!pdf));
  $('upload').setAttribute('aria-pressed',String(pdf));
  $('resume').hidden = pdf;
  $('drop').hidden = !pdf;
  reset();
}
$('paste').onclick = () => mode(false);
$('upload').onclick = () => mode(true);
$('resume').oninput = reset;
$('clear').onclick = () => {
  file = null;
  $('file').value = $('resume').value = '';
  reset();
  $(pdf ? 'drop' : 'resume').focus();
};
$('drop').onclick = () => $('file').click();
$('drop').ondragover = e => e.preventDefault();
$('drop').ondrop = e => {e.preventDefault(); file = e.dataTransfer.files[0]; reset()};
$('file').onchange = () => {file = $('file').files[0]; reset()};
$('toggle').onclick = () => {
  $('result').hidden = !$('result').hidden;
  $('json').hidden = !$('result').hidden;
  $('toggle').textContent = $('json').hidden ? 'View JSON' : 'View profile';
};
function render(p){
  const root = $('result');
  root.replaceChildren();
  const row = add(root,'div','','identity');
  add(row,'div',p.full_name.split(/\s+/).slice(0,2).map(s=>s[0]).join('').toUpperCase(),'avatar');
  const contact = add(row,'div','');
  add(contact,'h2',p.full_name);
  add(contact,'div',p.email,'muted');
  for(const key of ['experience','education','skills']){
    add(root,'h3',key);
    if(!p[key].length) add(root,'div','No entries found','muted');
    for(const item of p[key]){
      if(key==='skills') add(root,'span',item,'chip');
      else {
        add(root,'b',item.role || item.degree);
        add(root,'div',(item.company || item.institution)+' · '+(item.years || item.year),'muted');
      }
    }
  }
  const json = JSON.stringify(p,null,2);
  $('json').textContent = json;
  $('download').href = URL.createObjectURL(new Blob([json],{type:'application/json'}));
  $('toggle').disabled = $('download').hidden = false;
}
async function parse(){
  reset();
  const current = version;
  const body = pdf ? file : $('resume').value.trim();
  if(pdf && body && !/\.pdf$/i.test(body.name)){
    $('error').textContent = 'Choose a file with a .pdf extension.';
    return;
  }
  if(!body || (pdf && (!body.size || body.size>4194304))) {
    $('error').textContent = pdf ? 'Choose a non-empty PDF up to 4 MB.' : 'Paste a résumé or load the example.';
    return;
  }
  $('parse').disabled = true;
  $('parse').textContent = 'Parsing…';
  try{
    const response = await fetch('/api/parse',{method:'POST',headers:{'Content-Type':pdf?'application/pdf':'text/plain'},body});
    const data = await response.json();
    if(current!==version) return;
    if(!response.ok) $('error').textContent = data.detail;
    else render(data);
  }catch{
    if(current===version) $('error').textContent = 'The server could not process this request. Please try again.';
  }finally{
    if(current===version){
      $('parse').disabled = false;
      $('parse').textContent = 'Parse résumé  →';
    }
  }
}
$('parse').onclick = parse;
$('sample').onclick = () => {
  file = null;
  $('file').value = '';
  $('resume').value = example;
  mode(false);
  parse();
};
$('sample').click();
