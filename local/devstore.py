"""SQLite table with the small slice of the DynamoDB Table API that Store uses. Local development only."""
import json


def _plain(value):  # Decimal from Store.to_db
    return float(value) if value % 1 else int(value)


class LocalTable:
    def __init__(self, conn, name, sort, lock):
        self.c, self.t, self.sort, self.lock = conn, name, sort, lock
        with lock:
            conn.execute(f"create table if not exists {name}(user text, sk text, data text, primary key(user, sk))")

    def put_item(self, Item):
        with self.lock:
            self.c.execute(f"insert or replace into {self.t} values(?,?,?)",
                           (Item["userId"], Item[self.sort], json.dumps(Item, default=_plain)))
            self.c.commit()

    def query(self, KeyConditionExpression, Limit=20, ScanIndexForward=True, ExclusiveStartKey=None):
        user, forward = KeyConditionExpression, ScanIndexForward
        sql, args = f"select data, sk from {self.t} where user=?", [user]
        if ExclusiveStartKey:
            sql += f" and sk {'>' if forward else '<'} ?"
            args.append(ExclusiveStartKey[self.sort])
        sql += f" order by sk {'asc' if forward else 'desc'} limit ?"
        with self.lock:
            rows = self.c.execute(sql, args + [Limit + 1]).fetchall()
        page = rows[:Limit]
        out = {"Items": [json.loads(r[0]) for r in page]}
        if len(rows) > Limit:
            out["LastEvaluatedKey"] = {"userId": user, self.sort: page[-1][1]}
        return out

    def delete_item(self, Key, ConditionExpression=None):
        with self.lock:
            cur = self.c.execute(f"delete from {self.t} where user=? and sk=?", (Key["userId"], Key[self.sort]))
            self.c.commit()
        if cur.rowcount == 0:
            raise Exception("ConditionalCheckFailedException")
