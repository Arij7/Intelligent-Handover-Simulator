import { RadioTower, RotateCcw, Signal, Smartphone } from 'lucide-react';
import { PARAM_GROUPS, SPEED_OF_LIGHT } from '../config/simulationConfig';
import { IS_MATLAB_MODE, referencePathLoss, rssBounds } from '../services/simulationService';
import { formatNumber } from '../utils/format';
import Card from '../components/Card';
import { NumberField, Segmented } from '../components/FormControls';

const GROUP_ICONS = { physical: RadioTower, mobility: Smartphone, network: Signal };

function SettingField({ field, value, onChange }) {
  let control;
  if (field.readOnly) {
    control = (
      <span className="readonly-value">
        {value} {field.unit} <small>fixed</small>
      </span>
    );
  } else if (field.options) {
    control = (
      <Segmented
        ariaLabel={field.label}
        options={field.options}
        value={value}
        renderLabel={(option) => `${option}${field.optionSuffix ?? ''}`}
        onChange={(option) => onChange(field.key, option)}
      />
    );
  } else {
    control = (
      <div className="input-unit">
        <NumberField
          ariaLabel={field.label}
          value={value}
          min={field.min}
          max={field.max}
          step={field.step}
          onCommit={(next) => onChange(field.key, next)}
        />
        {field.unit && <span>{field.unit}</span>}
      </div>
    );
  }

  return (
    <div className="setting-row">
      <div className="setting-label">
        <span>{field.label}</span>
        {!field.readOnly && field.min !== undefined && (
          <small>
            {field.min} – {field.max} {field.unit}
          </small>
        )}
      </div>
      {control}
    </div>
  );
}

export default function Settings({ simulation }) {
  const { params, updateParam, resetParams } = simulation;
  const bounds = rssBounds(params);
  const derived = [
    ['Reference path loss PL(d0)', `${formatNumber(referencePathLoss(params), 2)} dB`],
    ['Wavelength', `${formatNumber(SPEED_OF_LIGHT / (params.frequencyGHz * 1e9), 3)} m`],
    ['RSS at 1 m', `${formatNumber(bounds.max)} dBm`],
    ['RSS at BS spacing', `${formatNumber(bounds.min)} dBm`],
    ['Spatial resolution', `${formatNumber(params.ueSpeed * params.timeStep, 2)} m / sample`],
  ];

  return (
    <div className="page">
      <Card
        title="Model parameters"
        subtitle="Changing a non-live parameter while a simulation runs resets it. Fixed values define the validated MATLAB scenario."
        actions={
          <button type="button" className="btn" onClick={resetParams}>
            <RotateCcw size={16} /> Reset to defaults
          </button>
        }
      >
        <div className="grid-3">
          {PARAM_GROUPS.map((group) => (
            <Card key={group.id} title={group.title} subtitle={group.description} icon={GROUP_ICONS[group.id]} className="card-inner">
              <div className="setting-list">
                {group.fields.map((field) => (
                  <SettingField key={field.key} field={field} value={params[field.key]} onChange={updateParam} />
                ))}
              </div>
            </Card>
          ))}
        </div>
      </Card>

      <Card title="Derived values" subtitle={IS_MATLAB_MODE ? 'Indicative local estimates from the current parameters (not used by the MATLAB simulation)' : 'Computed from the current parameters'}>
        <dl className="summary-list columns">
          {derived.map(([label, value]) => (
            <div key={label} className="summary-row">
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      </Card>
    </div>
  );
}
