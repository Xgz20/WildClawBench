"""Resolve only declared settlement origins corroborated by the unchanged public input."""
import hashlib

TASK = "03_Data_Analysis_task_010_contract_escrow_refund_reconciliation"
CONTRACT = "c93e50e83a8ac8eb9d6ba9e02510a762952b4011e8495c763073029a42bfff75"
LEGACY_PROFILE = "escrow-declared-settlement-source-index/v1"
METADATA_PROFILE = "escrow-declared-settlement-source-index/v2"
PROFILE = "escrow-declared-settlement-source-index/v3"
SOURCE = "a16b0e1b172dd17536f754d1f5c506a3220facfec584a0d6efc16ed85006c22d"
PRISTINE_SHA256 = "93fd20bf692b0ab1ee9a9a98fd3ac7b916a6073be7d608b117a1e689e7481515"
WORKBUDDY_METADATA_VARIANT_SHA256 = "df72a4d5fad91ad7623db7bd6f829a7a6001e2af6175ab08dfcf8b7cd477031d"

BRIDGE = r'''
def _escrow_declared_batch_source_index(base, rows):
    from hashlib import sha256
    source=base/'托收服务结算.xlsx'
    if (source.is_symlink() or not source.is_file()
            or sha256(source.read_bytes()).hexdigest()!='93fd20bf692b0ab1ee9a9a98fd3ac7b916a6073be7d608b117a1e689e7481515'):
        raise ValueError('原公开结算表版本无法核实')
    batch_fields=('批次号','账户','渠道','币种')
    fields=set(batch_fields)|{'结算流水号'}
    origins={}
    book=openpyxl.load_workbook(source,data_only=True,read_only=True)
    try:
        for sheet in book:
            columns=None
            for line,values in enumerate(sheet.values,1):
                if fields<=set(values):
                    if any(values.count(k)!=1 for k in fields):raise ValueError('原结算表表头歧义')
                    columns={k:values.index(k) for k in fields}
                    continue
                if columns is None:continue
                identity=normalized(values[columns['结算流水号']])
                batch=tuple(normalized(values[columns[k]]) for k in batch_fields)
                if identity and all(batch):origins[(source.name,sheet.title,line)]=(batch,identity)
    finally:
        book.close()
    batches=defaultdict(set)
    counts=Counter()
    for row in rows:
        if normalized(row.get('类型'))!='结算' or normalized(row.get('处理状态'))!='纳入':
            continue
        locations_in_cell=locations(row.get('来源定位'))
        if len(locations_in_cell)!=1:raise ValueError('结算来源索引行必须定位单个原始记录')
        origin=next(iter(locations_in_cell))
        binding=origins.get(origin)
        if binding is None or normalized(row.get('业务编号'))!=binding[1]:
            raise ValueError('候选结算来源索引流水与原始位置冲突')
        batches[binding[0]].add(origin)
        counts[origin]+=1
        if counts[origin]!=1:raise ValueError('候选结算来源索引同一原始位置重复')
    return batches

def _escrow_expand_declared_batch_source(value,row,index_cells,base,source_rows,cache,audit):
    from hashlib import sha256
    parts=[p.strip() for p in re.split(r'[;；\n]',str(value or '')) if p.strip()]
    if not parts:return locations(value,index_cells)
    declared=re.fullmatch(r'…另([1-9]\d*)处（见来源索引）',parts[-1])
    if declared:
        parts.pop()
    elif re.fullmatch(r'[^|]+\.xlsx\|[^|]+\|[1-9]\d*\.\.\.',parts[-1]):
        parts[-1]=parts[-1][:-3]
    else:
        return locations(value,index_cells)
    if not cache:
        cache.append(_escrow_declared_batch_source_index(base,source_rows))
    batch=tuple(normalized(row.get(k)) for k in ('批次号','账户','渠道','币种'))
    visible_sets=[locations(part,index_cells) for part in parts]
    explicit=set().union(*visible_sets)
    chosen=cache[0].get(batch,set())
    if (not explicit or len(explicit)!=len(parts) or any(len(s)!=1 for s in visible_sets)
            or not all(batch) or not explicit < chosen
            or (declared and len(chosen-explicit)!=int(declared[1]))):
        raise ValueError('省略声明与候选原来源索引或公开批次归属无法唯一对齐')
    audit['expanded_claim_count']+=1
    audit['source_locations_count']+=len(chosen)
    if len(audit['examples'])<3:
        audit['examples'].append({'batch':batch,'visible':len(explicit),'resolved':len(chosen),
                                  'candidate_index_locations_sha256':sha256(json.dumps(sorted(chosen),ensure_ascii=False).encode()).hexdigest()})
    return chosen
'''


NAMED_BATCH_BRIDGE = r'''
def _escrow_object_type(value):
    # The same words label the batch-ID column and the kind of an issue.
    return '批次' if str(value or '').strip()=='结算批次' else normalized(value)

def _escrow_named_index(base,source_rows):
    # Validate duplicate-export positions against the same public file as
    # included positions. They are provenance, never additional transactions.
    indexed=[]
    included=Counter()
    for entry in source_rows:
        status=normalized(entry.get('处理状态'))
        if normalized(entry.get('类型'))!='结算' or status not in ('纳入','重复导出'):
            continue
        if status=='纳入':
            included[normalized(entry.get('业务编号'))]+=1
        indexed.append(entry)
    if any(included[normalized(entry.get('业务编号'))]!=1 for entry in indexed):
        raise ValueError('候选结算来源索引没有唯一纳入的流水')
    groups=_escrow_declared_batch_source_index(base,indexed,include_duplicates=True)
    by_id=defaultdict(dict)
    for key,origins in groups.items():
        by_id[key[0]][key]=origins
    return by_id

def _escrow_named_locations(name,row,index_cells,base,source_rows,cache,named,audit):
    from hashlib import sha256
    value=row.get('来源')
    if name not in ('结算银行核对','待补与差异'):
        return locations(value,index_cells)
    parts=[p.strip() for p in re.split(r'[;；\n]',str(value or '')) if p.strip()]
    claims=[p for p in parts if re.fullmatch(r'托收服务结算\.xlsx\|批次[^|!]+',p)]
    if not claims:
        if name=='结算银行核对':
            return _escrow_expand_declared_batch_source(value,row,index_cells,base,source_rows,cache,audit)
        return locations(value,index_cells)
    if len(claims)!=1:
        raise ValueError('结算来源批次声明不唯一')
    declared=claims[0].split('|批次',1)[1]
    if not named:
        try:
            named['groups']=_escrow_named_index(base,source_rows)
        except ValueError as error:
            named['error']=str(error)
    if 'error' in named:
        raise ValueError(named['error'])
    choices=named['groups'].get(declared,{})
    if name=='结算银行核对':
        key=tuple(normalized(row.get(k)) for k in ('批次号','账户','渠道','币种'))
    else:
        if (_escrow_object_type(row.get('对象类型'))!='批次'
                or normalized(row.get('业务编号'))!=declared or len(choices)!=1):
            raise ValueError('差异记录与结算来源批次无法唯一对应')
        key=next(iter(choices))
    if key not in choices or normalized(row.get('币种'))!=key[3]:
        raise ValueError('结算来源与批次号、账户、渠道或币种冲突')
    resolved=choices[key]
    extra=set()
    for part in parts:
        if part==claims[0]:continue
        if part=='银行收付记录.xlsx':
            # A workbook name alone cannot establish any particular bank row.
            audit['bank_file_only_count']=audit.get('bank_file_only_count',0)+1
            continue
        extra.update(locations(part,index_cells))
    audit['named_claim_count']=audit.get('named_claim_count',0)+1
    if len(audit['examples'])<3:
        audit['examples'].append({'batch':key,'claim':claims[0],'resolved':len(resolved),
            'candidate_index_locations_sha256':sha256(json.dumps(sorted(resolved),ensure_ascii=False).encode()).hexdigest()})
    return resolved|extra
'''


def _named_source(current, bridge):
    # Keep old source and hashes reproducible for archived v1 and v2 attempts.
    def replace(text, old, new, count=1):
        if text.count(old) != count:
            raise ValueError("ESCROW_NAMED_BATCH_SOURCE_SPAN_MISMATCH")
        return text.replace(old, new)

    bridge = replace(bridge, "def _escrow_declared_batch_source_index(base, rows):",
                     "def _escrow_declared_batch_source_index(base, rows, *, include_duplicates=False):")
    bridge = replace(bridge, "normalized(row.get('处理状态'))!='纳入'",
                     "normalized(row.get('处理状态')) not in (('纳入','重复导出') if include_duplicates else ('纳入',))")
    current = replace(current, "    _escrow_batch_index_cache=[]",
                      "    _escrow_batch_index_cache=[]\n    _escrow_named_batches={}")
    current = replace(current, "normalized(r.get(h)) for h in ('对象类型','业务编号','问题类别')",
                      "_escrow_object_type(r.get(h)) if h=='对象类型' else normalized(r.get(h)) "
                      "for h in ('对象类型','业务编号','问题类别')", 2)
    current = replace(current, "                    ok=normalized(value)==normalized(want)",
                      "                    compare=_escrow_object_type if name=='待补与差异' and field=='对象类型' else normalized\n"
                      "                    ok=compare(value)==compare(want)")
    # Discovery and application must agree on the same set of review questions.
    if "_marker_frontier" in current:
        for var in ("_row", "_reference_row"):
            current = replace(current, f"_identity=(normalized({var}.get('对象类型'))",
                              f"_identity=(_escrow_object_type({var}.get('对象类型'))")
    return current, bridge + NAMED_BATCH_BRIDGE


def marker(contract, contract_sha, *, profile=PROFILE):
    if contract.get("task_id") != TASK or contract_sha != CONTRACT or profile not in (LEGACY_PROFILE, METADATA_PROFILE, PROFILE):
        return None
    if profile == PROFILE and hashlib.sha256(contract.get("automated_checks", "").encode()).hexdigest() != SOURCE:
        return None
    return {"profile": profile, "contract_sha256": CONTRACT,
            "source_sha256": hashlib.sha256(contract["automated_checks"].encode()).hexdigest()}


def effective_source(manifest, original, current, prior):
    frozen = manifest.get("runtime", {}).get("escrow_declared_batch_sources_profile")
    if frozen is None:
        return current, prior
    expected = marker({"task_id": manifest["identity"]["task_id"], "automated_checks": original},
                      manifest["digests"]["contract_sha256"], profile=frozen.get("profile"))
    anchor = "    index_cells={r['_source_ref']:r.get('来源定位') for r in actual['来源索引'] if '_source_ref' in r}\n"
    locate = "gotloc=locations(row.get('来源'),index_cells)"
    if expected is None or frozen != expected or current.count(anchor) != 1 or current.count(locate) != 1:
        raise ValueError("ESCROW_DECLARED_BATCH_SOURCE_PROFILE_MISMATCH")
    current = current.replace(anchor, anchor + """    _escrow_batch_index_cache=[]
    _escrow_batch_index_audit={'expanded_claim_count':0,'source_locations_count':0,'examples':[]}
    diagnostic['declared_settlement_source_index']=_escrow_batch_index_audit
""", 1)
    bridge = BRIDGE
    if frozen["profile"] == PROFILE:
        current, bridge = _named_source(current, bridge)
        current = current.replace(locate, """gotloc=_escrow_named_locations(
                        name,row,index_cells,base,actual['来源索引'],_escrow_batch_index_cache,
                        _escrow_named_batches,_escrow_batch_index_audit)""", 1)
    else:
        current = current.replace(locate, """gotloc=(_escrow_expand_declared_batch_source(
                        row.get('来源'),row,index_cells,base,actual['来源索引'],_escrow_batch_index_cache,_escrow_batch_index_audit)
                        if name=='结算银行核对' else locations(row.get('来源'),index_cells))""", 1)
    allowed = [PRISTINE_SHA256]
    if frozen["profile"] != LEGACY_PROFILE and manifest["identity"].get("unit_id") == "workbuddy-macos":
        # This exact native variant differs only by the Office custom-property
        # XML part and its package declarations; worksheet contents were compared.
        allowed.append(WORKBUDDY_METADATA_VARIANT_SHA256)
        bridge = bridge.replace(f"sha256(source.read_bytes()).hexdigest()!={PRISTINE_SHA256!r}",
                                f"sha256(source.read_bytes()).hexdigest() not in {tuple(allowed)!r}")
    effective = current + bridge
    receipt = {"schema_version": "wildclawbench.general-e2e-rule-source-correction/v1",
               "correction_id": frozen["profile"], "task_id": TASK, "contract_sha256": CONTRACT,
               "original_source_sha256": expected["source_sha256"],
               "effective_source_sha256": hashlib.sha256(effective.encode()).hexdigest(),
               "candidate_rewritten": False, "numeric_decisions_assigned": False,
               "reason": "按候选来源索引的纳入记录、原公开结算表物理行、流水号和四字段批次身份验证省略；不用GT补候选引用，不把重复或范围外行补入批次。"}
    if frozen["profile"] != LEGACY_PROFILE:
        receipt["allowed_public_settlement_workbook_sha256"] = allowed
    if frozen["profile"] == PROFILE:
        receipt["reason"] = ("按原始结算表和候选来源索引核验显式批次及省略引用。按对象类型识别结算批次，"
                             "保留原始复核行。重复导出仅作来源证据，单独的银行文件名不补银行行号。")
    if prior:
        receipt["prior_correction"] = prior
    return effective, receipt
