import { LightningElement, api } from 'lwc';
import { formatName } from 'c/nameUtils';

export default class AccountList extends LightningElement {
    @api accounts = [];

    renderedCallback() {
        this.template.querySelector('.names').innerHTML = this.accounts.map((a) => formatName(a.Name)).join('<br/>');
    }
}
