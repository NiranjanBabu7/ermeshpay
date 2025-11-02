import React, { useState } from "react";
import { createUser, getBalance, makeTransaction } from "./utils";

export default function Wallet() {
  const [username, setUsername] = useState("");
  const [publicKey, setPublicKey] = useState("");
  const [balance, setBalance] = useState(null);

  const handleCreateUser = async () => {
    const result = await createUser(username);
    setPublicKey(result.public_key);
    alert(`User created! Public key: ${result.public_key}`);
  };

  const handleRefreshBalance = async () => {
    if (!username) return alert("Enter username");
    const result = await getBalance(username);
    setBalance(result.balance);
  };

  return (
    <div>
      <h2>e₹ MeshPay Wallet</h2>
      <input
        type="text"
        placeholder="Username"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
      />
      <button onClick={handleCreateUser}>Create User</button>
      <div>
        <button onClick={handleRefreshBalance}>Refresh Tokens</button>
        {balance !== null && <p>Balance: {balance}</p>}
      </div>
      <div>
        {publicKey && <p>Public Key: {publicKey}</p>}
      </div>
    </div>
  );
}
