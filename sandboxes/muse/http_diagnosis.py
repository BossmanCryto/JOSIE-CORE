"""HTTP semantics from RFC 9110 and the bundled IANA snapshot."""
import csv
from pathlib import Path

with Path(__file__).with_name('status.csv').open(encoding='utf8',newline='') as f:
    names={int(r['Value']):r['Description'] for r in csv.DictReader(f) if r['Value'].isdigit()}
groups=['','Informational','Success','Redirection','Client error','Server error']
actions={
  200:'Validate the model, response ID and answer.',
  202:'Check the job status before assuming completion.',
  204:'No content returned. No model answer to validate.',
  304:'Use the validated cached representation for a conditional read.',
  400:'Check the request format and required fields.',
  401:'Check the authentication challenge and credential configuration.',
  402:'Check the provider billing message. This code is reserved.',
  403:'Read the provider refusal and check account access. Do not repeat unchanged.',
  404:'Check the endpoint and model identifier.',
  405:'Check the Allow header and request method.',
  408:'Check whether the operation ran before submitting again.',
  409:'Resolve the conflict with current resource state.',
  413:'Reduce request size.',415:'Check Content-Type and encoding.',
  422:'Check field values against the API schema.',
  429:'Check quotas and honor Retry-After if present.',
  502:'Check upstream availability and request history.',
  503:'Check service availability and Retry-After.',
  504:'Check whether the upstream operation completed before resubmitting.'
}
def diagnose(code):
    if type(code) is not int or not 100<=code<=599:
        raise ValueError('HTTP status must be an integer from 100 to 599')
    group=code//100
    default=['','Check for a final response or protocol switch.','Verify application-level success.',
             'Review redirect semantics. Never forward credentials automatically.',
             'Review the request and account permissions.','Check service health and request history.']
    return dict(http_status=code,description=names.get(code,'Unassigned'),category=groups[group],
                next_step=actions.get(code,default[group]))
