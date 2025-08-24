import { useState } from 'react';
import {
    Box,
    TextField,
    Button,
    List,
    ListItem,
    ListItemText,
    Typography,
} from '@mui/material';
import axios from 'axios';

const endpointMapping = {
    'Notion': 'notion',
    'Airtable': 'airtable',
    'Hubspot': 'hubspot',
};

export const DataForm = ({ integrationType, credentials }) => {
    const [loadedData, setLoadedData] = useState(null);
    const endpoint = endpointMapping[integrationType];

    const handleLoad = async () => {
        try {
            const formData = new FormData();
            formData.append('credentials', JSON.stringify(credentials));
            console.log(formData);
            const response = await axios.post(`http://localhost:8000/integrations/${endpoint}/load`, formData);
            console.log(response);
            const data = response.data;
            setLoadedData(data);
        } catch (e) {
            alert(e?.response?.data?.detail);
        }
    }

    return (
        <Box display='flex' justifyContent='center' alignItems='center' flexDirection='column' width='100%'>
          <Box display='flex' flexDirection='column' width='100%'>
            {loadedData && Array.isArray(loadedData) && (
              <List>
                {loadedData.map((item, index) => (
                  <ListItem key={item.id || index}>
                    <ListItemText
                      primary={item.name}
                      secondary={
                        <>
                          <Typography variant="body2">ID: {item.id}</Typography>
                          <Typography variant="body2">Type: {item.type}</Typography>
                          <Typography variant="body2">URL: <a href={item.url} target="_blank" rel="noreferrer">{item.url}</a></Typography>
                        </>
                      }
                    />
                  </ListItem>
                ))}
              </List>
            )}
            <Button onClick={handleLoad} sx={{mt: 2}} variant='contained'>
              Load Data
            </Button>
            <Button onClick={() => setLoadedData(null)} sx={{mt: 1}} variant='contained'>
              Clear Data
            </Button>
          </Box>
        </Box>
      );
}
