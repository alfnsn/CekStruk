from pydantic import BaseModel


class Item(BaseModel):
    nama: str
    qty: float | None = None
    harga: int
    diskon: int = 0


class Struk(BaseModel):
    item: list[Item] = []
    subtotal: int | None = None
    diskon: int = 0
    layanan: int = 0
    pajak: int = 0
    pembulatan: int = 0
    total: int | None = None
