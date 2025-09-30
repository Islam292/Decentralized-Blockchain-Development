import hashlib
import json
import requests
from typing import List, Dict, Any, Set
from block import Block

class DecentralizedBlockchain:
    def __init__(self):
        self.chain: List[Block] = []
        self.pending_transactions: List[Dict] = []
        self.difficulty = 4
        self.mining_reward = 100
        self.nodes: Set[str] = set()
        self.create_genesis_block()
    
    def create_genesis_block(self):
 
        genesis_block = Block(
            index=0,
            transactions=[],
            timestamp=time.time(),
            previous_hash="0" * 64,
            nonce=0
        )
        genesis_block.hash = genesis_block.calculate_hash()
        self.chain.append(genesis_block)
    
    @property
    def last_block(self) -> Block:
        return self.chain[-1]
    
    def create_transaction(self, sender: str, recipient: str, amount: float, signature: str = "", data: Dict = None) -> int:

        transaction = {
            "sender": sender,
            "recipient": recipient,
            "amount": amount,
            "timestamp": time.time(),
            "signature": signature,
            "data": data or {}
        }
        
        self.pending_transactions.append(transaction)
        return self.last_block.index + 1
    
    def mine_pending_transactions(self, mining_reward_address: str) -> bool:
        if not self.pending_transactions:
            print("No transactions to mine")
            return False

        reward_transaction = {
            "sender": "NETWORK_REWARD",
            "recipient": mining_reward_address,
            "amount": self.mining_reward,
            "timestamp": time.time(),
            "signature": "mining_reward",
            "data": {"type": "mining_reward"}
        }
        
        block_transactions = self.pending_transactions.copy()
        block_transactions.append(reward_transaction)
        
        new_block = Block(
            index=len(self.chain),
            transactions=block_transactions,
            timestamp=time.time(),
            previous_hash=self.last_block.hash
        )
        
        print("Mining block...")
        new_block.mine_block(self.difficulty)
        
        if self.add_block(new_block):
            self.pending_transactions = []
            print(f"Block mined successfully! Reward sent to: {mining_reward_address}")
            self.broadcast_new_block(new_block)
            return True
        
        return False
    
    def add_block(self, block: Block) -> bool:
        if self.is_valid_new_block(block, self.last_block):
            self.chain.append(block)
            return True
        return False
    
    def is_valid_new_block(self, new_block: Block, previous_block: Block) -> bool:
        if not hasattr(new_block, 'hash') or not hasattr(new_block, 'previous_hash'):
            return False
        

        if previous_block.index + 1 != new_block.index:
            print("Invalid block index")
            return False
        

        if previous_block.hash != new_block.previous_hash:
            print("Invalid previous hash")
            return False
        

        if new_block.calculate_hash() != new_block.hash:
            print("Invalid block hash")
            return False
        

        if not new_block.hash.startswith("0" * self.difficulty):
            print("Proof of work is invalid")
            return False
        
        return True
    
    def is_chain_valid(self, chain: List[Block] = None) -> bool:
        chain_to_check = chain or self.chain
        if (chain_to_check[0].index != 0 or 
            chain_to_check[0].previous_hash != "0" * 64):
            return False

        for i in range(1, len(chain_to_check)):
            current_block = chain_to_check[i]
            previous_block = chain_to_check[i-1]
            
            if not self.is_valid_new_block(current_block, previous_block):
                return False
        
        return True
    
    def get_balance(self, address: str) -> float:
        balance = 0.0
        
        for block in self.chain:
            for transaction in block.transactions:
                if transaction["sender"] == address:
                    balance -= transaction["amount"]
                if transaction["recipient"] == address:
                    balance += transaction["amount"]
        
        return balance
    
    def register_node(self, address: str):
        parsed_url = address.strip("/")
        self.nodes.add(parsed_url)
        print(f"Node registered: {parsed_url}")
    
    def resolve_conflicts(self) -> bool:
        neighbors = self.nodes
        new_chain = None
        max_length = len(self.chain)
        
        print("Resolving conflicts...")
        
        for node in neighbors:
            try:
                response = requests.get(f"{node}/chain")
                if response.status_code == 200:
                    data = response.json()
                    length = data["length"]
                    chain_data = data["chain"]
                    
                    chain = []
                    for block_dict in chain_data:
                        chain.append(Block.from_dict(block_dict))

                    if length > max_length and self.is_chain_valid(chain):
                        max_length = length
                        new_chain = chain
            except requests.exceptions.RequestException:
                continue
        
        if new_chain:
            self.chain = new_chain
            print("Chain replaced with longer valid chain")
            return True
        
        print("Current chain is authoritative")
        return False
    
    def broadcast_new_block(self, block: Block):
        block_data = block.to_dict()
        
        for node in self.nodes:
            try:
                requests.post(f"{node}/blocks/new", 
                            json=block_data, timeout=2)
                print(f"Block broadcasted to {node}")
            except requests.exceptions.RequestException:
                print(f"Failed to broadcast to {node}")
    
    def to_dict(self) -> Dict:
        return {
            "chain": [block.to_dict() for block in self.chain],
            "pending_transactions": self.pending_transactions,
            "difficulty": self.difficulty,
            "mining_reward": self.mining_reward,
            "nodes": list(self.nodes)
        }
    
    @classmethod
    def from_dict(cls, data: Dict):
        blockchain = cls()
        blockchain.chain = [Block.from_dict(block_dict) for block_dict in data["chain"]]
        blockchain.pending_transactions = data["pending_transactions"]
        blockchain.difficulty = data["difficulty"]
        blockchain.mining_reward = data["mining_reward"]
        blockchain.nodes = set(data["nodes"])
        return blockchain