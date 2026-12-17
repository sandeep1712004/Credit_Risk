(() => {
  const numeric = {
    person_age: {label:'Age', min:20, max:100, integer:true},
    person_income: {label:'Annual income', min:4000, max:2039784},
    person_emp_length: {label:'Employment length', min:0, max:60},
    loan_amnt: {label:'Loan amount', min:500, max:35000},
    loan_int_rate: {label:'Interest rate', min:5.42, max:23.22},
    cb_person_cred_hist_length: {label:'Credit history length', min:2, max:30, integer:true}
  };
  const categories = {
    person_home_ownership:['RENT','OWN','MORTGAGE','OTHER'],
    loan_intent:['PERSONAL','EDUCATION','MEDICAL','VENTURE','HOMEIMPROVEMENT','DEBTCONSOLIDATION'],
    loan_grade:['A','B','C','D','E','F','G'],
    cb_person_default_on_file:['N','Y']
  };
  function setError(field,message){
    field.setAttribute('aria-invalid',message?'true':'false');
    let error=field.parentElement.querySelector('.field-error');
    if(!error){error=document.createElement('small');error.className='field-error';error.setAttribute('aria-live','polite');field.insertAdjacentElement('afterend',error)}
    error.textContent=message||'';
    if(!message)error.remove();
  }
  function validateField(field){
    const name=field.name, value=field.value.trim(); let error='';
    if(field.required&&!value)error='This field is required.';
    else if(name==='applicant_reference'&&value.length>100)error='Use 100 characters or fewer.';
    else if(numeric[name]&&value){const rule=numeric[name], number=Number(value);
      if(!Number.isFinite(number))error=`${rule.label} must be a valid number.`;
      else if(rule.integer&&!Number.isInteger(number))error=`${rule.label} must be a whole number.`;
      else if(number<rule.min||number>rule.max)error=`Enter ${rule.label.toLowerCase()} from ${rule.min} to ${rule.max}, the observed training data range.`;
    }else if(categories[name]&&value&&!categories[name].includes(value))error='Select a supported category.';
    setError(field,error);return !error;
  }
  function updateRatio(form){
    const income=form.elements.person_income.value, amount=form.elements.loan_amnt.value, preview=form.querySelector('[data-ratio-preview]');
    preview.value=income&&amount?'Calculated by API on submit':'';
  }
  function validateForm(form){
    const fields=[...form.querySelectorAll('[name]')];let valid=true;
    for(const field of fields)if(!validateField(field))valid=false;
    updateRatio(form);
    return valid;
  }
  document.addEventListener('DOMContentLoaded',()=>{
    const form=document.querySelector('[data-assessment-form]');if(!form)return;
    form.querySelectorAll('[name]').forEach(field=>{
      field.addEventListener('input',()=>{validateField(field);if(['person_income','loan_amnt'].includes(field.name)){const preview=form.querySelector('[data-ratio-preview]');setError(preview,'');updateRatio(form)}});
      field.addEventListener('change',()=>validateField(field));
      field.addEventListener('blur',()=>validateField(field));
    });
    updateRatio(form);
  });
  window.CrediAssessmentValidation={validateForm,validateField,setError,updateRatio};
})();
