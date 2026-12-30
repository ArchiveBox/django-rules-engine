// The field schema controls both the comparisons and the value editor.
// Keep the editable tree separate from the compact value sent to Django.
window.RuleQuery = function(root, schema, options = {}) {
  const serialize = options.onChange;
  const negatives = {not_exact:'exact', not_contains:'icontains', not_in:'in', ...options.negatives};
  const initial = options.defaultRule || {field:schema.fields[0].name, lookup:schema.fields[0].operators[0], value:null};
  const defaultRule = () => ({...initial});
  let rules = options.value ? normalize(options.value) : null;
  root.classList.add('rule-query');

  function normalize(node) {
    if (!node.op) {
      if (negatives[node.lookup]) return {op:'NOT',rules:[{...node,lookup:negatives[node.lookup]}]};
      return node;
    }
    const members=node.rules.map(normalize);
    if (node.op==='NOT') return members[0].op==='NOT' ? members[0].rules[0] : {op:'NOT',rules:members};
    while (members.length>2) members.splice(0,2,{op:node.op,rules:members.slice(0,2)});
    return {...node,rules:members};
  }
  function compact(node) {
    if (!node.op) return node;
    const children=node.rules.map(compact);
    return node.op!=='NOT' && children.length===1 ? children[0] : {...node,rules:children};
  }
  const specs = new Map(schema.fields.map(field => [field.name, field]));
  const relationLookups = new Set(['exact', 'in', 'isnull', 'present']);
  const labels = new Map(Object.entries(schema.related_selected || {}).map(([model, choices]) =>
    [model, new Map(choices.map(choice => [String(choice.id), choice.name]))]));
  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function select(options, value, label, change) {
    const control = element('select');
    control.setAttribute('aria-label', label);
    options.forEach(([key, text]) => control.add(new Option(text, key)));
    control.value = String(value ?? '');
    control.addEventListener('change', () => {change(control.value); serialize();});
    return control;
  }
  function button(label, action, className='') {
    const control = element('button', className, label);
    control.type = 'button';
    control.addEventListener('click', action);
    return control;
  }
  function input(type, value, label, change) {
    const control = element('input'); control.type = type; control.value = value ?? '';
    control.setAttribute('aria-label', label); control.required = true;
    if (type === 'number') {control.step='any';control.inputMode='decimal';}
    control.addEventListener('input', () => {change(control.value); serialize(300);});
    return control;
  }
  function renderRelatedValues(row, node, model) {
    const multiple = node.lookup === 'in';
    const picker = options.pickers?.[model];
    const selected = multiple ? (Array.isArray(node.value) ? node.value.slice() : []) : (node.value == null ? [] : [node.value]);
    if (!labels.has(model)) labels.set(model, new Map());
    const known = labels.get(model);
    const chips = element('div', 'tag-pills');
    const search = element('input');
    search.type = 'search';
    search.placeholder = 'Find an existing value…';
    search.setAttribute('aria-label', 'Find an existing value');
    search.autocomplete = 'off';
    const choices = element('select');
    choices.setAttribute('aria-label', 'Choose an existing value');
    choices.hidden = true;
    let available = new Map();
    function sync() {
      chips.replaceChildren();
      for (const id of selected) {
        const name = known.get(String(id)) || 'Unavailable selection';
        const chip = element('span', 'tag-pill', name);
        if (known.has(String(id))) options.decorate?.[model]?.(chip, name);
        const remove = button('×', () => {
          selected.splice(selected.indexOf(id), 1);
          sync();
        }, 'tag-remove-btn');
        remove.setAttribute('aria-label', 'Remove ' + name);
        chip.append(remove);
        chips.append(chip);
      }
      (picker ? choices : search).setCustomValidity(selected.length ? '' : 'Choose an existing value.');
      node.value = multiple ? selected.slice() : (selected[0] ?? null);
      serialize();
    }
    row.classList.add('rule-relation-value');
    if (picker) {
      // The existing picker can page through a hierarchy. The chips retain
      // the same exact/in value format as the text lookup below.
      choices.hidden = false;
      Object.assign(choices.dataset, picker.dataset);
      const placeholder = new Option(picker.placeholder, '', true, true);
      placeholder.disabled = true;
      choices.add(placeholder);
      choices.addEventListener('change', () => {
        const id = choices.value;
        if (!id) return;
        known.set(id, choices.selectedOptions[0].text);
        if (!multiple) selected.length = 0;
        if (!selected.includes(id)) selected.push(id);
        choices.value = '';
        sync();
      });
      row.append(chips, choices);
      window.RecordPicker.mount(choices);
      sync();
      return;
    }
    function show(results, emptyLabel = 'No matches') {
      available = new Map(results.filter(item => !selected.some(id => String(id) === String(item.id)))
        .map(item => [String(item.id), item]));
      choices.replaceChildren(new Option(available.size ? 'Select a result…' : emptyLabel, ''));
      for (const [key, item] of available) choices.add(new Option(item.name, key));
      choices.hidden = false;
    }
    const find = window.RecordPicker.connect(
      search,
      window.RecordPicker.lookup(options.relatedUrl, () => ({ related_field: node.field })),
      ({choices: results = [], error}) => show(results, error ? 'Could not load choices' : 'No matches'),
    );
    search.addEventListener('focus', () => find());
    search.addEventListener('keydown', event => {
      if (event.key === 'ArrowDown' && !choices.hidden) {
        event.preventDefault();
        choices.focus();
      } else if (event.key === 'Enter') {
        event.preventDefault();
        if (!choices.hidden) choices.focus();
      }
    });
    choices.addEventListener('change', () => {
      const item = available.get(choices.value);
      if (!item) return;
      known.set(String(item.id), item.name);
      if (multiple) selected.push(item.id);
      else selected.splice(0, selected.length, item.id);
      search.value = '';
      choices.hidden = true;
      sync();
      search.focus();
    });
    row.append(chips, search, choices);
    sync();
  }

  function renderValue(row, node, spec) {
    if (['isnull','present'].includes(node.lookup)) return;
    if (options.values?.[spec.type]) {
      options.values[spec.type](row, node, labels);
    } else if (spec.related_model) {
      const model = schema.related_fields?.[spec.name];
      if (model && ['exact', 'in'].includes(node.lookup)) renderRelatedValues(row, node, model);
      else row.append(element('span', 'rule-legacy-value', 'Existing selection is not editable here.'));
    } else if (['in','not_in'].includes(node.lookup)) {
      row.append(input('text', Array.isArray(node.value) ? node.value.join(', ') : node.value, 'Values, separated by commas', value => node.value=value.split(',').map(part => part.trim())));
    } else if (node.lookup === 'past_days') {
      row.append(input('number', node.value, 'Days', value => node.value=value));
    } else if (spec.type === 'boolean' || (spec.choices.length && node.lookup==='exact')) {
      const options = spec.type === 'boolean' ? [['true','Yes'],['false','No']] : spec.choices;
      node.value ??= spec.type === 'boolean' ? true : options[0][0];
      row.append(select(options, node.value, 'Value', value => node.value=spec.type === 'boolean' ? value==='true' : value));
    } else if (spec.units.length) {
      if (typeof node.value !== 'object' || node.value === null) node.value={amount:node.value || '', unit:'B'};
      const quantity = element('div','rule-quantity');
      quantity.append(input('number', node.value.amount, 'Amount', value => node.value.amount=value),
        select(spec.units.map(unit => [unit,unit]), node.value.unit, 'Unit', value => node.value.unit=value));
      row.append(quantity);
    } else {
      const type = spec.type === 'number' ? 'number' : spec.type === 'date' ? 'date' : 'text';
      const value = spec.type === 'json' && typeof node.value === 'object' ? JSON.stringify(node.value) : node.value;
      row.append(input(type, value, 'Value', value => {
        if (spec.type === 'json' && node.lookup !== 'has_key') {
          try {node.value=JSON.parse(value);} catch (_) {node.value=value;}
        } else node.value=value;
      }));
    }
  }
  function renderNode(node, replace, remove) {
    const negated=node.op==='NOT';
    const item=negated ? node.rules[0] : node;
    const row=element('div',item.op ? 'rule-group' : 'rule-condition');
    function changePolarity(value) {replace(value==='not' ? {op:'NOT',rules:[item]} : item);render();}
    function nest() {replace({op:'AND',rules:[node,defaultRule()]});render();}
    function action(label,title,callback) {
      const control=button(label,callback,'rule-remove');
      control.title=title;control.setAttribute('aria-label',title);return control;
    }
    if (item.op) {
      const heading=element('div','rule-group-heading');
      heading.append(select([['is','Group'],['not','NOT group']],negated ? 'not' : 'is','Group polarity',changePolarity));
      const actions=element('div','rule-actions');
      actions.append(action('⊞','Nest group',nest));
      if (remove) actions.append(action('×','Remove group',remove));
      heading.append(actions);row.append(heading);
      item.rules.forEach((child,index) => {
        if (index) {
          const join=element('div','rule-join');
          join.append(select([['AND','AND'],['OR','OR']],item.op,'Join rules',value => {item.op=value;render();}));
          row.append(join);
        }
        row.append(renderNode(child,value => {item.rules[index]=value;},item.rules.length>1 ? () => {item.rules.splice(index,1);render();} : null));
      });
      if (item.rules.length<2 || node === rules) {
        const toolbar=element('div','rule-group-toolbar');
        function append(child) {
          if (item.rules.length < 2) item.rules.push(child);
          else rules = {op:'AND', rules:[node, child]};
          render();
        }
        toolbar.append(button('+ Rule',() => append(defaultRule())),
          button('+ Group',() => append({op:'AND',rules:[defaultRule()]})));
        row.append(toolbar);
      }
    } else {
      const spec=specs.get(item.field) || specs.get(initial.field);
      row.append(select(schema.fields.map(field => [field.name,field.label]),item.field,'Field',value => {
        const next = specs.get(value);
        item.field=value;
        item.lookup=next.related_model && !schema.related_fields?.[value] ? 'present' : next.operators[0];
        item.value=null;render();
      }));
      const polarity=select([['is','IS'],['not','IS NOT']],negated ? 'not' : 'is','Condition polarity',changePolarity);
      polarity.className='rule-polarity';row.append(polarity);
      const operators = spec.operators.filter(op => !negatives[op] && (
        !spec.related_model || op === item.lookup || (relationLookups.has(op) && (schema.related_fields?.[spec.name] || ['isnull', 'present'].includes(op)))
      ));
      row.append(select(operators.map(op => [op,({exact:'equal to',icontains:'containing',istartswith:'starting with',iendswith:'ending with',in:'one of',isnull:'empty',present:'present',...options.operatorLabels})[op] || schema.operators[op].replace(/^is /,'')]),item.lookup,'Comparison',value => {
        item.lookup=value;item.value=null;render();
      }));
      const value=element('div','rule-value');renderValue(value,item,spec);row.append(value);
      const actions=element('div','rule-actions');actions.append(action('⊞','Nest condition in group',nest));
      if (remove) actions.append(action('×','Remove condition',remove));
      row.append(actions);
    }
    row.classList.toggle('is-negated',negated);
    return row;
  }

  function render() {
    root.replaceChildren();
    if (rules) {
      const group=rules.op==='NOT' ? rules.rules[0] : rules;
      if (!group.op && !options.disabled) rules={op:'AND',rules:[rules]};
      root.append(renderNode(rules,value => {rules=value;}));
      if (!options.disabled) root.append(button(options.removeLabel || 'Remove rules', () => {rules=null;render();}));
    } else {
      root.append(button('+ Rule', () => {rules={op:'AND',rules:[defaultRule()]};render();}));
    }
    if (options.disabled) root.querySelectorAll('input,select,button').forEach(control => control.disabled=true);
    serialize();
  }
  return {
    render, element, select, input, button,
    get value() { return rules ? compact(rules) : null; },
  };
};

document.addEventListener('DOMContentLoaded', () => {
  for (const root of document.querySelectorAll('[data-rule-query]')) {
    const field = root.nextElementSibling;
    const editor = window.RuleQuery(root, JSON.parse(root.dataset.ruleQuery), {
      value: field.value ? JSON.parse(field.value) : null,
      disabled: field.disabled,
      onChange() { field.value = editor.value ? JSON.stringify(editor.value) : ''; },
    });
    editor.render();
  }
});
