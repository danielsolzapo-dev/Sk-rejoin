def save(data,uid,alias,note,color=''):
    if len(alias)>32 or len(note)>500:raise ValueError()
    data[str(uid)]=dict(alias=alias.strip(),note=note,color=color)

def matches(entry,query):
    return query.casefold() in (entry.get('alias','')+' '+entry.get('note','')).casefold()

