import json

import pyarrow as pa
import pyarrow.parquet as pq

from struk import data


def test_unduh_hf(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / "data").mkdir(parents=True)
    label = {
        "gt_parse": {},
        "meta": {"version": "2.0.0", "split": "validation", "image_id": 7},
        "valid_line": [
            {
                "category": "menu.nm",
                "group_id": 1,
                "sub_group_id": 0,
                "words": [{"text": "KOPI", "is_key": 0}],
            },
            {
                "category": "menu.price",
                "group_id": 1,
                "sub_group_id": 0,
                "words": [{"text": "18.000", "is_key": 0}],
            },
            {
                "category": "total.total_price",
                "group_id": 2,
                "sub_group_id": 0,
                "words": [{"text": "TOTAL", "is_key": 1}, {"text": "18.000", "is_key": 0}],
            },
        ],
    }
    tabel = pa.table({"image": [{"bytes": b"png", "path": None}], "ground_truth": [json.dumps(label)]})
    pq.write_table(tabel, repo / "data" / "validation-00000-of-00001-abc.parquet")
    monkeypatch.setattr("huggingface_hub.snapshot_download", lambda *a, **k: str(repo))
    monkeypatch.setattr(data, "AKAR", tmp_path / "cord")

    assert data.unduh_hf("validasi") == 1
    [(nomor, gambar, struk, versi)] = data.muat("validasi")
    assert (nomor, versi) == ("00007", "2.0.0")
    assert gambar.read_bytes() == b"png"
    assert (struk.item[0].harga, struk.total) == (18000, 18000)
