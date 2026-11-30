
CREATE TABLE IF NOT EXISTS pedidos (
    pedido_id UUID PRIMARY KEY,
    producto TEXT NOT NULL,
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    estado VARCHAR(60) NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    pago_id TEXT,
    comprobante_id TEXT,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
