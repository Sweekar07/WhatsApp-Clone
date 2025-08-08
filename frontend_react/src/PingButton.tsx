// import React, { useState } from 'react';
// import axios from 'axios';

// function PingButton() {
//   const [response, setResponse] = useState(null);
//   const [error, setError] = useState(null);

//   const handlePing = async () => {
//     try {
//       const res = await axios.get('http://localhost:8000/ping');
//       setResponse(res.data.message); // auto-parsed
//       setError(null);
//     } catch (err) {
//       setError(err.message);
//       setResponse(null);
//     }
//   };

//   return (
//     <div>
//       <button onClick={handlePing}>Ping API</button>
//       {response && <p>Response: {response}</p>}
//       {error && <p style={{ color: 'red' }}>Error: {error}</p>}
//     </div>
//   );
// }

// export default PingButton;


import { useState } from 'react';

function PingButton() {
  const [response, setResponse] = useState(null);
  const [error, setError] = useState(null);

  const handlePing = async () => {
    try {
      const res = await fetch('http://localhost:8000/ping');
      if (!res.ok) throw new Error('Network response was not OK');
      const data = await res.json();
      setResponse(data.message);
      setError(null);
    } catch (err: any) {
      setError(err.message);
      setResponse(null);
    }
  };

  return (
    <div>
      <button onClick={handlePing}>Ping API</button>
      {response && <p>Response: {response}</p>}
      {error && <p style={{ color: 'red' }}>Error: {error}</p>}
    </div>
  );
}

export default PingButton;
