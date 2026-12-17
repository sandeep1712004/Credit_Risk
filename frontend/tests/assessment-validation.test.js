const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const window = {};
const document = { addEventListener() {}, createElement() { return {textContent:'',setAttribute(){},remove(){}}; } };
vm.runInNewContext(fs.readFileSync('frontend/js/assessment.js','utf8'),{window,document,Number,Array});

const valid={applicant_reference:'Case 101',person_age:'35',person_income:'75000',person_home_ownership:'RENT',person_emp_length:'4',loan_intent:'PERSONAL',loan_grade:'B',loan_amnt:'12000',loan_int_rate:'10.2',cb_person_default_on_file:'N',cb_person_cred_hist_length:'8'};
function makeForm(values){
  const fields=[];
  const form={elements:{},querySelectorAll(){return fields},querySelector(){return this.preview}};
  function field(name,value,required=true){
    const parent={error:null,querySelector(){return this.error}};
    const f={name,value,required,parentElement:parent,attrs:{},setAttribute(k,v){this.attrs[k]=v},insertAdjacentElement(_where,node){this.parentElement.error=node;node.remove=()=>{this.parentElement.error=null}}};
    fields.push(f);if(name)form.elements[name]=f;return f;
  }
  for(const [name,value] of Object.entries(values))field(name,value);
  form.preview=field('', '', false);
  return form;
}

test('valid complete applicant values pass and ratio preview is derived',()=>{
  const form=makeForm(valid);
  assert.equal(window.CrediAssessmentValidation.validateForm(form),true);
  assert.equal(form.preview.value,'Calculated by API on submit');
});

test('empty required fields receive field-level errors',()=>{
  const form=makeForm({...valid,person_age:'',person_income:'',person_home_ownership:''});
  assert.equal(window.CrediAssessmentValidation.validateForm(form),false);
  for(const name of ['person_age','person_income','person_home_ownership'])assert.equal(form.elements[name].attrs['aria-invalid'],'true');
});

test('field error clears when the value becomes valid',()=>{
  const form=makeForm({...valid,person_age:''});
  window.CrediAssessmentValidation.validateForm(form);
  const age=form.elements.person_age;
  assert.equal(age.attrs['aria-invalid'],'true');
  age.value='35';
  assert.equal(window.CrediAssessmentValidation.validateField(age),true);
  assert.equal(age.attrs['aria-invalid'],'false');
  assert.equal(age.parentElement.error,null);
});

for(const [field,value] of [['person_age','35.5'],['person_age','-1'],['person_income','abc'],['person_income','-1'],['person_emp_length','-0.1'],['loan_amnt','0'],['loan_amnt','abc'],['loan_int_rate','-1'],['cb_person_cred_hist_length','2.5'],['person_home_ownership','LEASE'],['loan_intent','WEDDING'],['loan_grade','H'],['cb_person_default_on_file','YES']]){
  test(`invalid ${field} value is blocked`,()=>{
    const form=makeForm({...valid,[field]:value});
    assert.equal(window.CrediAssessmentValidation.validateForm(form),false);
    assert.equal(form.elements[field].attrs['aria-invalid'],'true');
  });
}

test('loan-to-income ratio calculation remains on the backend',()=>{
  const form=makeForm({...valid,loan_amnt:'35000',person_income:'4000'});
  assert.equal(window.CrediAssessmentValidation.validateForm(form),true);
  assert.equal(form.preview.value,'Calculated by API on submit');
});
