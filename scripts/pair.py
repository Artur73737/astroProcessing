"""Versioni, coppie RGB e singoli FITS dell'archivio astrophoto."""
import argparse
import re
from pathlib import Path
import cv2
import numpy as np
from astropy.io import fits

def require(test, message):
    if not test:
        raise ValueError(message)

import struct
import zlib

def verify_png(data, expected):
    require(data[:8]==b"\x89PNG\r\n\x1a\n" and data[24:26]==bytes([16,0 if expected.ndim==2 else 2]),"Formato PNG16 incoerente")
    pos=8
    stream=bytearray()
    while pos<len(data):
        size,kind=struct.unpack_from(">I4s",data,pos)
        stop=pos+8+size
        require(stop+4<=len(data) and zlib.crc32(data[pos+4:stop])==struct.unpack_from(">I",data,stop)[0],"Chunk PNG corrotto")
        if kind==b"IDAT":stream.extend(data[pos+8:stop])
        pos=stop+4
        if kind==b"IEND":break
    require(kind==b"IEND" and pos==len(data) and len(stream)>=11,"PNG incompleto")
    pos=2
    while True:
        flags,n,inv=struct.unpack_from("<BHH",stream,pos)
        require(flags & 6 == 0 and n+inv==65535,"DEFLATE compresso o non valido")
        pos+=5+n
        if flags & 1:break
    require(pos==len(stream)-4,"Lunghezza DEFLATE errata")
    decoded=cv2.imdecode(np.frombuffer(data,np.uint8),cv2.IMREAD_UNCHANGED)
    require(decoded is not None and decoded.dtype==np.uint16 and np.array_equal(decoded,expected),"Pixel PNG diversi dai FITS")


def reserve(root):
    require(root.is_dir(), "Soggetto inesistente")
    dirs = [root / n for n in ("out", "temp", "script")]
    for d in dirs:
        d.mkdir(exist_ok=True)
        require(d.resolve().parent == root, "Percorso esterno al soggetto")
    ids = [int(p.name[1:]) for d in dirs for p in d.iterdir()
           if re.fullmatch(r"v[0-9]+", p.name)]
    name = "v" + str(next(i for i in range(1,len(ids)+2) if i not in ids))
    for d in dirs:
        (d / name).mkdir()
    print(dirs[0] / name)

def pair(folder, export, single=None, fallback=None):
    require(folder.parent.name == "out" and re.fullmatch(r"v[1-9][0-9]*", folder.name),
            "Indicare out/vN")
    frames = []
    geometry = None
    for side in ([None] if single else ("con", "senza")):
        suffix = single.name if single else "_" + side + "_stelle.fits"
        paths = [single] if single else list(folder.glob("*" + suffix))
        require(len(paths) == 1, "Serve un unico FITS " + suffix)
        p = paths[0]
        require(p.resolve().parent == folder, "FITS esterno")
        d,h = fits.getdata(p,header=True)
        if single and d.ndim==2:
            d=d[None]
        require(d.ndim==3 and d.shape[0] in ((1,3) if single else (3,)) and h["BITPIX"]==-32,"Serve FITS float32 nel formato previsto")
        require(np.isfinite(d).all() and d.min() >= 0 and d.max() <= 1, "Verificare range e stretch")
        order = str(h.get("ROWORDER") or fallback or ("UNKNOWN" if single else "BOTTOM-UP")).strip().upper()
        require(order in ("TOP-DOWN","BOTTOM-UP"), "ROWORDER non riconosciuto")
        key = (p.name[:-len(suffix)], d.shape, order)
        require(geometry is None or geometry == key, "Coppia incoerente")
        geometry = key
        print(p.name, d.shape,order,"min/max",d.min(),d.max(),"campioni a 0 o 1",np.count_nonzero((d==0)|(d==1)))
        if export:
            target = p.with_suffix(".png")
            require(not target.is_symlink() and target.resolve().parent==folder,"Destinazione esterna")
            if order == "BOTTOM-UP":
                d = d[:,::-1,:]
            bgr = np.rint(d[::-1].transpose(1,2,0).astype("float64")*65535).astype("uint16")
            if d.shape[0]==1: bgr=bgr[:,:,0]
            if target.exists():
                verify_png(target.read_bytes(),bgr)
                print("Verificato esistente",target)
            elif export=="verify":
                raise ValueError("Manca "+str(target))
            else:
                frames.append((target,bgr))
    created = []
    try:
        for target,bgr in frames:
            ok,buf = cv2.imencode(".png",bgr,[cv2.IMWRITE_PNG_COMPRESSION,0])
            require(ok,"Codifica fallita")
            with target.open("xb") as f:
                created.append(target)
                f.write(buf.tobytes())
            data = target.read_bytes()
            verify_png(data,bgr)
            print("Verificato",target)
    except Exception:
        for path in created:
            path.unlink(missing_ok=True)
        raise

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["new","check","verify","export"])
    parser.add_argument("path",type=Path)
    parser.add_argument("--approved",action="store_true")
    parser.add_argument("--single",action="store_true",help="Passa un singolo FITS lunare o planetario in out/vN")
    parser.add_argument("--order",choices=["TOP-DOWN","BOTTOM-UP"],help="Solo se ROWORDER manca e il verso è verificato")
    args = parser.parse_args()
    if args.action == "export" and not args.approved:
        parser.error("Serve approvazione esplicita per esportare")
    root = args.path.resolve()
    if args.single:
        require(args.action!="new" and root.is_file() and root.suffix.lower() in (".fit",".fits",".fts"),"Indicare il singolo FITS")
        require(not root.stem.lower().endswith(("_con_stelle","_senza_stelle")),"Per i campi stellari verifica la coppia")
        pair(root.parent,False if args.action=="check" else args.action,root,args.order)
    elif args.action == "new":
        reserve(root)
    else:
        pair(root,False if args.action=="check" else args.action,fallback=args.order)

