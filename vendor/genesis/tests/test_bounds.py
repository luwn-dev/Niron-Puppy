"""Finite information/algebra checks; independent test-only reference."""
from itertools import product

MARKERS = b"@!%&^~GHIJKLMNOPQRST"


def main():
    tags = bytes([0])+MARKERS
    assert len(set(tags)) == len(tags) == 21
    codes = {(tag << 8)|v for tag,v in product(tags,range(256))}
    assert len(codes)==5376
    width=(len(codes)-1).bit_length()
    assert width==13 and 2**(width-1)<len(codes)<=2**width
    for i,tag in enumerate(tags):
        for v in range(256):
            dense=(i<<8)|v
            assert tags[dense>>8]==tag and dense&255==v
            assert ((tag<<8)|v).to_bytes(2,"little")==bytes([v,tag])
    for s in range(65536//4+1):
        r=(65536-4*s)//3
        assert 2*(r+s)<=43690
        assert (13*(r+s)+7)//8<=35499
    # Finite byte-domain proof of disjoint bit insertion.
    for hi,lo in product(range(16),repeat=2):
        v=(hi<<4)|lo
        assert v==16*hi+lo and (v>>4,v&15)==(hi,lo)
    print("NCB: 5376 injective records, 13-bit fixed-width bound, capacity and nibble algebra passed")


if __name__=="__main__":
    main()
