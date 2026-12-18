import { render, screen } from '@testing-library/react';
import App from './App';
beforeEach(() => { global.fetch = jest.fn(() => Promise.resolve({ json: () => Promise.resolve([]) })); });
test('renders title', () => { render(<App />); expect(screen.getByText('Secops-matrix')).toBeTruthy(); });
