# PostgreSQL Settings Management UI - Technical Design

## Executive Summary

This document outlines the technical design for a web-based user interface that enables administrators to visualize, review, and modify PostgreSQL database settings. The system provides a safe, intuitive interface for managing configuration parameters with validation, change tracking, and rollback capabilities.

## 1. System Overview

### 1.1 Purpose
Provide database administrators with a graphical interface to:
- View current PostgreSQL configuration settings
- Understand parameter meanings, valid ranges, and current values
- Modify settings with appropriate validation
- Track changes and maintain audit history
- Apply changes safely with rollback capability

### 1.2 Scope
- **In Scope**: Runtime-modifiable PostgreSQL parameters, configuration visualization, change management, validation
- **Out of Scope**: Physical database management, backup/restore, query execution, user management

## 2. Architecture

### 2.1 High-Level Architecture

```
┌─────────────────┐
│   Web Browser   │
│   (React SPA)   │
└────────┬────────┘
         │ HTTPS
         │
┌────────▼────────┐
│   API Gateway   │
│   (nginx/traefik)│
└────────┬────────┘
         │
┌────────▼────────┐
│  Backend API    │
│  (Node.js/      │
│   Python/Go)    │
└────────┬────────┘
         │
┌────────▼────────┐
│   PostgreSQL    │
│   Database      │
└─────────────────┘
```

### 2.2 Component Architecture

#### Frontend Layer
- **Framework**: React with TypeScript
- **State Management**: React Query + Zustand/Redux
- **UI Components**: shadcn/ui or Material-UI
- **Form Management**: React Hook Form + Zod validation

#### Backend Layer
- **API Framework**: Express.js (Node) / FastAPI (Python) / Gin (Go)
- **Authentication**: JWT-based with role-based access control (RBAC)
- **Database Connection**: pg library (Node) / psycopg3 (Python) / pgx (Go)

#### Database Layer
- **Connection Pooling**: PgBouncer or built-in pooling
- **Change Tracking**: Dedicated audit schema

## 3. Data Model

### 3.1 Core Entities

#### PostgreSQL Settings (Read from pg_settings)
```sql
-- System view (read-only)
SELECT 
    name,              -- Parameter name
    setting,           -- Current value
    unit,              -- Unit of measurement
    category,          -- Setting category
    short_desc,        -- Brief description
    extra_desc,        -- Extended description
    context,           -- When parameter can be changed
    vartype,           -- Data type
    source,            -- Configuration source
    min_val,           -- Minimum value
    max_val,           -- Maximum value
    enumvals,          -- Enum values (if applicable)
    boot_val,          -- Default value
    reset_val,         -- Reset value
    pending_restart    -- Requires restart
FROM pg_settings;
```

#### Change History (Custom table)
```sql
CREATE TABLE config_change_history (
    id SERIAL PRIMARY KEY,
    parameter_name VARCHAR(255) NOT NULL,
    old_value TEXT,
    new_value TEXT,
    changed_by VARCHAR(255) NOT NULL,
    changed_at TIMESTAMP DEFAULT NOW(),
    change_context VARCHAR(50), -- 'user', 'superuser', 'postmaster'
    applied BOOLEAN DEFAULT FALSE,
    applied_at TIMESTAMP,
    rollback_id INTEGER REFERENCES config_change_history(id),
    notes TEXT,
    session_id VARCHAR(255)
);

CREATE INDEX idx_change_history_param ON config_change_history(parameter_name);
CREATE INDEX idx_change_history_time ON config_change_history(changed_at);
```

#### Saved Configurations (Templates)
```sql
CREATE TABLE saved_configurations (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    configuration JSONB NOT NULL, -- Key-value pairs
    created_by VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW(),
    tags TEXT[]
);
```

### 3.2 Setting Categories

Group settings by PostgreSQL's built-in categories:
- Resource Usage (Memory, Disk, Background Writer)
- Write-Ahead Log (Checkpoints, Archiving)
- Replication
- Query Tuning (Planner, Executor)
- Reporting and Logging
- Client Connection Defaults
- Lock Management
- Error Handling
- Autovacuum
- Custom Options

## 4. API Design

### 4.1 RESTful Endpoints

#### Get All Settings
```
GET /api/v1/settings
Query Parameters:
  - category: string (optional)
  - search: string (optional)
  - context: string (optional) - 'user', 'superuser', 'postmaster'
  - page: integer
  - limit: integer

Response:
{
  "data": [
    {
      "name": "shared_buffers",
      "currentValue": "128MB",
      "unit": "8kB",
      "category": "Resource Usage / Memory",
      "description": "Sets the number of shared memory buffers",
      "context": "postmaster",
      "dataType": "integer",
      "minValue": "16",
      "maxValue": "1073741823",
      "requiresRestart": true,
      "source": "configuration file",
      "canModify": false
    }
  ],
  "pagination": {
    "total": 350,
    "page": 1,
    "limit": 50
  }
}
```

#### Get Single Setting
```
GET /api/v1/settings/{name}

Response:
{
  "name": "work_mem",
  "currentValue": "4MB",
  "unit": "kB",
  "category": "Resource Usage / Memory",
  "shortDesc": "Sets the maximum memory to be used for query workspaces",
  "fullDesc": "...",
  "context": "user",
  "dataType": "integer",
  "minValue": "64",
  "maxValue": "2147483647",
  "enumValues": null,
  "defaultValue": "4096",
  "requiresRestart": false,
  "canModify": true,
  "recommendations": {
    "suggested": "8MB",
    "reason": "Based on typical OLTP workload"
  }
}
```

#### Update Setting
```
POST /api/v1/settings/{name}
Content-Type: application/json

Request:
{
  "value": "8MB",
  "notes": "Increased for better query performance",
  "applyImmediately": true
}

Response:
{
  "success": true,
  "changeId": 12345,
  "requiresRestart": false,
  "applied": true,
  "message": "Setting updated successfully"
}
```

#### Batch Update
```
POST /api/v1/settings/batch
Content-Type: application/json

Request:
{
  "changes": [
    {"name": "work_mem", "value": "8MB"},
    {"name": "maintenance_work_mem", "value": "64MB"}
  ],
  "notes": "Memory optimization",
  "applyImmediately": false
}

Response:
{
  "success": true,
  "sessionId": "uuid",
  "changes": [
    {"name": "work_mem", "status": "pending", "changeId": 123},
    {"name": "maintenance_work_mem", "status": "pending", "changeId": 124}
  ],
  "requiresRestart": false
}
```

#### Get Change History
```
GET /api/v1/settings/history
Query Parameters:
  - parameterName: string (optional)
  - startDate: ISO8601
  - endDate: ISO8601
  - changedBy: string (optional)

Response:
{
  "data": [
    {
      "id": 12345,
      "parameterName": "work_mem",
      "oldValue": "4MB",
      "newValue": "8MB",
      "changedBy": "admin@example.com",
      "changedAt": "2025-03-01T10:30:00Z",
      "applied": true,
      "notes": "Performance optimization"
    }
  ]
}
```

#### Rollback Change
```
POST /api/v1/settings/rollback/{changeId}

Response:
{
  "success": true,
  "newChangeId": 12346,
  "message": "Successfully rolled back to previous value"
}
```

#### Apply Pending Changes
```
POST /api/v1/settings/apply
Content-Type: application/json

Request:
{
  "sessionId": "uuid"
}

Response:
{
  "success": true,
  "applied": 15,
  "failed": 0,
  "requiresRestart": true,
  "restartRequired": ["shared_buffers", "max_connections"]
}
```

### 4.2 WebSocket Events (Optional)

For real-time updates when settings change:
```
ws://api.example.com/ws/settings

Events:
- setting.changed: {"name": "work_mem", "value": "8MB", "user": "admin"}
- setting.applied: {"sessionId": "uuid", "status": "success"}
```

## 5. Security Considerations

### 5.1 Authentication & Authorization

```typescript
// Role definitions
enum Role {
  VIEWER = 'viewer',       // Read-only access
  OPERATOR = 'operator',   // Can modify user-context settings
  ADMIN = 'admin',         // Can modify all settings
  SUPER_ADMIN = 'super_admin' // Full access including dangerous settings
}

// Permission matrix
const permissions = {
  [Role.VIEWER]: ['read'],
  [Role.OPERATOR]: ['read', 'write:user'],
  [Role.ADMIN]: ['read', 'write:user', 'write:superuser'],
  [Role.SUPER_ADMIN]: ['read', 'write:*', 'rollback', 'apply']
};
```

### 5.2 Input Validation

```typescript
// Validation rules
interface ValidationRule {
  dataType: 'integer' | 'real' | 'bool' | 'string' | 'enum';
  minValue?: number;
  maxValue?: number;
  enumValues?: string[];
  pattern?: RegExp;
  unit?: string;
}

// Example validation
function validateSetting(name: string, value: string): ValidationResult {
  const setting = getSettingMetadata(name);
  
  // Type validation
  if (setting.dataType === 'integer') {
    const numValue = parseInt(value);
    if (isNaN(numValue)) {
      return { valid: false, error: 'Must be an integer' };
    }
    if (numValue < setting.minValue || numValue > setting.maxValue) {
      return { valid: false, error: `Must be between ${setting.minValue} and ${setting.maxValue}` };
    }
  }
  
  // Enum validation
  if (setting.enumValues && !setting.enumValues.includes(value)) {
    return { valid: false, error: `Must be one of: ${setting.enumValues.join(', ')}` };
  }
  
  return { valid: true };
}
```

### 5.3 SQL Injection Prevention

```python
# Use parameterized queries
def update_setting(name: str, value: str):
    # Validate setting name against pg_settings
    valid_settings = get_valid_setting_names()
    if name not in valid_settings:
        raise ValueError("Invalid setting name")
    
    # Use PostgreSQL's built-in SET command
    cursor.execute(
        "SELECT set_config(%s, %s, false)",
        (name, value)
    )
```

### 5.4 Audit Trail

Every change must be logged with:
- Who made the change
- What was changed (old → new value)
- When the change was made
- From which IP address
- Whether the change was applied
- Any notes/justification

## 6. Frontend Design

### 6.1 Page Structure

#### Main Settings Dashboard
```
┌────────────────────────────────────────┐
│  PostgreSQL Settings Manager           │
│  ┌──────────┐  ┌──────────┐           │
│  │ Search   │  │ Category▼│  [Apply]  │
│  └──────────┘  └──────────┘           │
├────────────────────────────────────────┤
│  Categories (Sidebar)                  │
│  ☑ Memory (15)                        │
│  ☐ WAL (8)                            │
│  ☐ Replication (12)                   │
│  ☐ Query Tuning (20)                  │
│                                        │
│  Filters                               │
│  ☑ Show only modifiable                │
│  ☐ Show pending changes                │
│  ☐ Requires restart                    │
├────────────────────────────────────────┤
│  Settings List                         │
│  ┌──────────────────────────────────┐ │
│  │ shared_buffers         128MB  🔒 │ │
│  │ Memory / Shared Buffers          │ │
│  │ Requires restart                 │ │
│  └──────────────────────────────────┘ │
│  ┌──────────────────────────────────┐ │
│  │ work_mem               4MB    📝 │ │
│  │ Memory / Query Workspace         │ │
│  │ [Edit]                           │ │
│  └──────────────────────────────────┘ │
└────────────────────────────────────────┘
```

#### Setting Detail View
```
┌────────────────────────────────────────┐
│  work_mem                              │
│  Current Value: 4MB                    │
│  ┌──────────────────────────────────┐ │
│  │ New Value: [8      ] [MB ▼]      │ │
│  └──────────────────────────────────┘ │
│                                        │
│  Description:                          │
│  Sets the maximum memory to be used... │
│                                        │
│  Details:                              │
│  • Type: Integer                       │
│  • Range: 64kB - 2TB                   │
│  • Context: User (no restart needed)   │
│  • Current Source: Configuration file  │
│  • Default: 4MB                        │
│                                        │
│  Recommendations:                      │
│  💡 For OLTP: 4-8MB                    │
│  💡 For Analytics: 64-256MB            │
│                                        │
│  Change History (last 5):              │
│  2025-03-01 admin: 2MB → 4MB          │
│  2025-02-15 admin: 4MB → 2MB          │
│                                        │
│  [Cancel]  [Apply Change]              │
└────────────────────────────────────────┘
```

### 6.2 Key UI Components

#### SettingCard Component
```typescript
interface SettingCardProps {
  setting: PostgresSetting;
  onEdit: (name: string) => void;
  isPending?: boolean;
}

const SettingCard: React.FC<SettingCardProps> = ({ setting, onEdit, isPending }) => {
  return (
    <Card className={isPending ? 'border-yellow-500' : ''}>
      <CardHeader>
        <div className="flex justify-between items-start">
          <div>
            <CardTitle>{setting.name}</CardTitle>
            <CardDescription>{setting.shortDesc}</CardDescription>
          </div>
          <Badge variant={setting.requiresRestart ? 'destructive' : 'secondary'}>
            {setting.context}
          </Badge>
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex justify-between items-center">
          <div>
            <span className="text-2xl font-bold">{setting.currentValue}</span>
            {setting.unit && <span className="text-muted-foreground ml-2">{setting.unit}</span>}
          </div>
          {setting.canModify && (
            <Button onClick={() => onEdit(setting.name)}>Edit</Button>
          )}
        </div>
      </CardContent>
    </Card>
  );
};
```

#### EditSettingModal Component
```typescript
interface EditSettingModalProps {
  setting: PostgresSetting;
  onSave: (name: string, value: string, notes: string) => Promise<void>;
  onClose: () => void;
}

const EditSettingModal: React.FC<EditSettingModalProps> = ({ setting, onSave, onClose }) => {
  const [value, setValue] = useState(setting.currentValue);
  const [notes, setNotes] = useState('');
  const [validation, setValidation] = useState<ValidationResult>();

  const handleValueChange = (newValue: string) => {
    setValue(newValue);
    setValidation(validateSetting(setting.name, newValue));
  };

  return (
    <Dialog open onOpenChange={onClose}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Edit {setting.name}</DialogTitle>
          <DialogDescription>{setting.shortDesc}</DialogDescription>
        </DialogHeader>
        
        <div className="space-y-4">
          {setting.dataType === 'enum' ? (
            <Select value={value} onValueChange={handleValueChange}>
              {setting.enumValues.map(val => (
                <SelectItem key={val} value={val}>{val}</SelectItem>
              ))}
            </Select>
          ) : (
            <Input 
              value={value} 
              onChange={(e) => handleValueChange(e.target.value)}
              className={validation?.valid === false ? 'border-red-500' : ''}
            />
          )}
          
          {validation?.valid === false && (
            <Alert variant="destructive">
              <AlertDescription>{validation.error}</AlertDescription>
            </Alert>
          )}
          
          <Textarea 
            placeholder="Notes (optional)" 
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
          
          {setting.requiresRestart && (
            <Alert>
              <AlertCircle className="h-4 w-4" />
              <AlertDescription>
                This setting requires a database restart to take effect.
              </AlertDescription>
            </Alert>
          )}
        </div>
        
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>Cancel</Button>
          <Button 
            onClick={() => onSave(setting.name, value, notes)}
            disabled={validation?.valid === false}
          >
            Save Change
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
};
```

### 6.3 State Management

```typescript
// Using Zustand for global state
interface SettingsStore {
  settings: PostgresSetting[];
  pendingChanges: Map<string, PendingChange>;
  filters: SettingsFilters;
  
  fetchSettings: () => Promise<void>;
  updateSetting: (name: string, value: string, notes: string) => Promise<void>;
  applyPendingChanges: () => Promise<void>;
  rollbackChange: (changeId: number) => Promise<void>;
  setFilters: (filters: Partial<SettingsFilters>) => void;
}

const useSettingsStore = create<SettingsStore>((set, get) => ({
  settings: [],
  pendingChanges: new Map(),
  filters: { category: null, searchTerm: '', showModifiableOnly: false },
  
  fetchSettings: async () => {
    const response = await api.getSettings(get().filters);
    set({ settings: response.data });
  },
  
  updateSetting: async (name, value, notes) => {
    const result = await api.updateSetting(name, value, notes, false);
    const pendingChanges = get().pendingChanges;
    pendingChanges.set(name, { value, notes, changeId: result.changeId });
    set({ pendingChanges: new Map(pendingChanges) });
  },
  
  // ... other actions
}));
```

## 7. Implementation Phases

### Phase 1: Foundation (2-3 weeks)
- Set up project structure (frontend + backend)
- Implement authentication/authorization
- Create database schema for audit trail
- Build API endpoints for reading settings
- Create basic UI for viewing settings

### Phase 2: Core Functionality (3-4 weeks)
- Implement setting modification logic
- Add validation layer
- Build edit UI components
- Implement change tracking
- Add search and filtering

### Phase 3: Advanced Features (2-3 weeks)
- Batch update functionality
- Rollback capability
- Change history view
- Saved configuration templates
- Setting recommendations

### Phase 4: Polish & Safety (2 weeks)
- Comprehensive testing
- Error handling
- Loading states and optimistic updates
- Documentation
- Security audit

## 8. Testing Strategy

### 8.1 Unit Tests
- Validation functions
- API endpoints (mocked database)
- React components (Jest + React Testing Library)

### 8.2 Integration Tests
- End-to-end API workflows
- Database interaction tests
- Authentication/authorization flows

### 8.3 E2E Tests
- User journeys (Playwright/Cypress)
- Setting modification workflows
- Rollback scenarios

### 8.4 Security Tests
- SQL injection attempts
- Authorization bypass attempts
- Input fuzzing

## 9. Deployment Considerations

### 9.1 Environment Variables
```bash
# Backend
DATABASE_URL=postgresql://user:pass@localhost:5432/postgres
JWT_SECRET=your-secret-key
ALLOWED_ORIGINS=https://settings-ui.example.com
LOG_LEVEL=info

# Frontend
REACT_APP_API_URL=https://api.example.com
REACT_APP_WS_URL=wss://api.example.com
```

### 9.2 Docker Deployment
```yaml
version: '3.8'
services:
  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - REACT_APP_API_URL=http://backend:4000
      
  backend:
    build: ./backend
    ports:
      - "4000:4000"
    environment:
      - DATABASE_URL=postgresql://postgres:password@db:5432/postgres
    depends_on:
      - db
      
  db:
    image: postgres:16
    environment:
      - POSTGRES_PASSWORD=password
    volumes:
      - pgdata:/var/lib/postgresql/data
      
volumes:
  pgdata:
```

### 9.3 Monitoring
- Track API response times
- Monitor failed setting changes
- Alert on unauthorized access attempts
- Database connection pool metrics

## 10. Future Enhancements

### 10.1 Advanced Features
- **AI-Powered Recommendations**: Analyze workload patterns and suggest optimal settings
- **Configuration Presets**: One-click profiles (OLTP, OLAP, Mixed)
- **Impact Analysis**: Predict performance impact before applying changes
- **Multi-Database Support**: Manage settings across multiple PostgreSQL instances
- **Diff View**: Compare configurations across environments (dev/staging/prod)

### 10.2 Integration Possibilities
- Grafana dashboards for setting changes over time
- Slack/Teams notifications for critical changes
- GitOps workflow: settings as code
- Terraform/Ansible integration

## 11. Risk Assessment

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Incorrect setting causes database crash | High | Medium | Validation, staging environment testing, easy rollback |
| Unauthorized access to critical settings | High | Low | Strong auth, RBAC, audit logging |
| Performance degradation from poor settings | Medium | Medium | Recommendations, warnings for dangerous values |
| Loss of configuration history | Medium | Low | Regular backups, immutable audit log |
| UI becomes unresponsive with many settings | Low | Low | Pagination, virtualization, lazy loading |

## 12. Success Metrics

- **Usability**: Time to find and modify a setting < 30 seconds
- **Safety**: Zero unintended database crashes from setting changes
- **Adoption**: 80% of DBAs prefer UI over manual configuration
- **Audit**: 100% of changes tracked with full context
- **Performance**: API response time < 200ms for read operations

## Conclusion

This technical design provides a comprehensive foundation for building a PostgreSQL settings management UI. The system prioritizes safety, usability, and auditability while providing the flexibility needed for professional database administration.

The phased approach allows for iterative development and early feedback, while the architecture supports future enhancements and scaling requirements.
