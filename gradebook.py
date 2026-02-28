"""Offline gradebook simulation. All records belong to the demo."""
from dataclasses import dataclass, replace
from decimal import Decimal
from preview import slot, score, Review, allowed


@dataclass(frozen=True)
class Cell:
    key: str
    mark: Decimal | None = None
    locked: bool = False

    def __post_init__(self):
        object.__setattr__(self, "key", slot(self.key))
        if self.mark is not None:
            object.__setattr__(self, "mark", score(str(self.mark)))
        if type(self.locked) is not bool:
            raise ValueError("permission")


def pages(cells, size=2):
    if type(size) is not int or size < 1:
        raise ValueError("page size")
    cells = tuple(cells)
    return tuple((i//size+1, cells[i:i+size]) for i in range(0,len(cells),size))


def roster():
    return tuple(Cell("DEMO-0"+str(i), 0 if i == 2 else None, i == 6)
                 for i in range(1,7))


def discover(sequence, expected=6):
    cells = {}
    for index, (number, batch) in enumerate(sequence,1):
        if number != index or not batch:
            raise ValueError("incomplete page")
        for cell in batch:
            if cell.key in cells:
                raise ValueError("duplicate control")
            cells[cell.key] = cell
    if len(cells) != expected:
        raise ValueError("incomplete roster")
    return tuple(cells.values())


@dataclass(frozen=True)
class Snapshot:
    revision: int
    cells: tuple

    def __post_init__(self):
        if type(self.revision) is not int or self.revision < 0:
            raise ValueError("revision")
        object.__setattr__(self,"cells",discover(pages(self.cells)))

    def marks(self):
        return {c.key:c.mark for c in self.cells}


def initial():
    return Snapshot(0,roster())


CLEAN = "slot,score\nDEMO-01,75.25\nDEMO-02,0\nDEMO-03,90\nDEMO-05,0"


def inspect(snapshot, sheet):
    locked = {c.key for c in snapshot.cells if c.locked}
    for number,key,value,state in Review(snapshot.marks(),sheet).rows:
        if key in locked and state == "ready":
            value,state = None,"locked"
        yield number,key,value,state


def targets(snapshot, rows, size=2):
    if not allowed(rows):
        raise ValueError("blocked review")
    locations = {cell.key:(page,i) for page,batch in pages(snapshot.cells,size)
                 for i,cell in enumerate(batch,1)}
    return tuple((*locations[key],key,value) for _,key,value,status in rows
                 if status == "ready")


@dataclass(frozen=True)
class Proposal:
    source: Snapshot
    sheet: str

    def rows(self):
        return tuple(inspect(self.source,self.sheet))

    def authorize(self,current,phrase):
        if current != self.source:
            raise RuntimeError("expired")
        if phrase != "APPLY DEMO":
            raise ValueError("confirmation required")
        return targets(current,self.rows())


def write(cells,target):
    page,row,key,value = target
    index = (page-1)*2+row-1
    if row not in (1,2) or not 0 <= index < len(cells):
        raise RuntimeError("missing control")
    old = cells[index]
    if old.key != key or old.locked or old.mark is not None:
        raise RuntimeError("control changed")
    cells[index] = replace(old,mark=value)


def verified(original, working, rows):
    expected = {key:value for _,key,value,state in rows if state=="ready"}
    if len(original.cells) != len(working):
        return False
    for old,new in zip(original.cells,working):
        if new != replace(old,mark=expected.get(old.key,old.mark)):
            return False
    return True


def apply(current,proposal,phrase,writer=write):
    batch = proposal.authorize(current,phrase)
    working = list(current.cells)
    for target in batch:
        writer(working,target)
    if not verified(current,working,proposal.rows()):
        raise RuntimeError("readback mismatch")
    return Snapshot(current.revision+1,tuple(working))


def fail_on(page):
    def interrupted(cells,target):
        if target[0]==page:
            raise RuntimeError("interrupted")
        write(cells,target)
    return interrupted


class Desk:
    def __init__(self):
        self.current = initial()
        self.pending = None

    def begin(self,sheet):
        self.pending = None
        candidate = Proposal(self.current,sheet)
        rows = candidate.rows()
        self.pending = candidate
        return rows

    def cancel(self):
        self.pending = None

    def confirm(self,phrase,writer=write):
        if self.pending is None:
            raise RuntimeError("no review")
        request,self.pending = self.pending,None
        self.current = apply(self.current,request,phrase,writer)
        return self.current


class ReversibleDesk(Desk):
    previous = None

    def confirm(self,phrase,writer=write):
        before = self.current
        result = super().confirm(phrase,writer)
        self.previous = before
        return result

    def undo(self):
        if self.previous is None or self.previous.revision+1 != self.current.revision:
            raise RuntimeError("undo unavailable")
        self.cancel()
        self.current = replace(self.previous,revision=self.current.revision+1)
        self.previous = None
        return self.current


def receipt(before,after):
    if [c.key for c in before.cells] != [c.key for c in after.cells]:
        raise ValueError("roster mismatch")
    return dict(revision=after.revision,
                changed=sum(a.mark!=b.mark for a,b in zip(before.cells,after.cells)),
                filled=sum(c.mark is not None for c in after.cells))


def scenario(name):
    choices = {
        "Ready":(CLEAN,write),
        "Duplicate":(CLEAN+"\nDEMO-01,5",write),
        "Locked":(CLEAN+"\nDEMO-06,55",write),
        "Occupied":(CLEAN.replace("02,0","02,1"),write),
        "Interrupted":(CLEAN,fail_on(3)),
        "Lost write":(CLEAN,lambda cells,t: None),
    }
    return choices[name]


def view(snapshot):
    return [[c.key,"Blank" if c.mark is None else str(c.mark),c.locked]
            for c in snapshot.cells]


def simulate(name):
    sheet,writer = scenario(name)
    desk = ReversibleDesk()
    start = desk.current
    rows = desk.begin(sheet)
    state = "blocked"
    data = dict(before=view(start), ready=allowed(rows),
                rows=[[k,str(v) if v is not None else "-",s] for _,k,v,s in rows])
    if data["ready"]:
        try:
            desk.confirm("APPLY DEMO",writer)
            state = "applied"
        except RuntimeError as error:
            state = str(error)
    data.update(state=state,after=view(desk.current),receipt=receipt(start,desk.current))
    if state=="applied":
        data["restored"] = view(desk.undo())
    return data


def data_block():
    import json
    cases = {name:simulate(name) for name in
             ("Ready","Duplicate","Locked","Occupied","Interrupted","Lost write")}
    return json.dumps(cases).replace("<",r"\u003c")


def shell():
    return """<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Avenue • Practice gradebook</title>
<script id=cases type=application/json>""" + data_block() + "</script>"
